"""
JSON REST API 엔드포인트
- 백엔드에서 JSON 반환 → 프론트엔드 fetch
- AI 호출 실패 시 status: error로 반환
"""
import json
from datetime import datetime, timedelta
from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.http import require_GET, require_POST
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone

from .models import UserProfile, Transaction
from . import services
from .services import AIServiceError


def _get_user():
    user = UserProfile.objects.filter(id=settings.DEMO_USER_ID).first()
    if not user:
        from .mock_data import setup_demo_data
        user = setup_demo_data()
    return user


def _ai_error_response(error):
    """AI 에러를 JSON으로 반환"""
    return JsonResponse({
        "status": "error",
        "error_type": "AI_SERVICE_ERROR",
        "message": str(error),
    }, status=503, json_dumps_params={"ensure_ascii": False, "indent": 2})


# ============================================================
# 1. 거래내역 raw 데이터 (AI 불필요)
# ============================================================
@require_GET
def api_transactions_raw(request):
    user = _get_user()
    limit = int(request.GET.get("limit", 20))
    transactions = list(user.transactions.all()[:limit])

    return JsonResponse({
        "status": "success",
        "data_source": "MOCK_OPEN_BANKING_API",
        "user_id": user.id,
        "fetched_at": timezone.now().isoformat(),
        "count": len(transactions),
        "transactions": [
            {
                "transaction_id": f"TX{t.id:08d}",
                "date": t.date.isoformat(),
                "amount": t.amount,
                "merchant_name": t.merchant,
                "category": t.category,
                "type": t.tx_type,
                "raw_description": f"{t.merchant} 결제",
            }
            for t in transactions
        ],
    }, json_dumps_params={"ensure_ascii": False, "indent": 2})


# ============================================================
# 2. 라벨링되지 않은 raw 거래내역
# ============================================================
@require_GET
def api_transactions_unlabeled(request):
    user = _get_user()
    transactions = list(user.transactions.all()[:15])
    raw_data = services.get_unlabeled_transactions(transactions)
    return JsonResponse({
        "status": "success",
        "message": "오픈뱅킹 API에서 받은 원본 데이터입니다 (카테고리 미분류)",
        "count": len(raw_data),
        "transactions": raw_data,
    }, json_dumps_params={"ensure_ascii": False, "indent": 2})


# ============================================================
# 3. AI 카테고리 분류 (AI 필수)
# ============================================================
@csrf_exempt
@require_POST
def api_categorize(request):
    try:
        body = json.loads(request.body)
        merchants = body.get("merchants", [])
    except Exception:
        return JsonResponse({"status": "error", "message": "Invalid JSON"}, status=400)

    if not merchants:
        return JsonResponse({"status": "error", "message": "merchants 필드 필요"}, status=400)

    try:
        result = services.categorize_transactions_ai(merchants)
    except AIServiceError as e:
        return _ai_error_response(e)

    return JsonResponse({
        "status": "success",
        "ai_engine": "Claude",
        "categorized": result,
    }, json_dumps_params={"ensure_ascii": False, "indent": 2})


# ============================================================
# 4. 소비 분석 API (AI 필수)
# ============================================================
@require_GET
def api_analysis(request):
    user = _get_user()
    transactions = list(user.transactions.all())

    try:
        analysis = services.analyze_spending_pattern(transactions)
    except AIServiceError as e:
        return _ai_error_response(e)

    return JsonResponse({
        "status": "success",
        "ai_engine": "Claude",
        "analysis": analysis,
        "consumer_type": services.diagnose_consumer_type(transactions),
        "time_pattern": services.analyze_time_pattern(transactions),
        "month_compare": services.analyze_month_compare(transactions),
        "simulation": services.simulate_saving(transactions),
    }, json_dumps_params={"ensure_ascii": False, "indent": 2})


# ============================================================
# 5. 일별 지출 API (AI 불필요)
# ============================================================
@require_GET
def api_daily(request):
    user = _get_user()
    transactions = list(user.transactions.all())
    cat = request.GET.get("cat", "전체")
    daily = services.analyze_daily_spending(transactions, cat)

    daily_serialized = dict(daily)
    daily_serialized["recent_14_days"] = [
        {**d, "date": d["date"].isoformat()}
        for d in daily["recent_14_days"]
    ]

    return JsonResponse({
        "status": "success",
        "data": daily_serialized,
    }, json_dumps_params={"ensure_ascii": False, "indent": 2})


# ============================================================
# 6. 챗봇 메시지 API (AI 필수)
# ============================================================
@csrf_exempt
@require_POST
def api_chatbot(request):
    try:
        body = json.loads(request.body)
        message = body.get("message", "").strip()
        history = body.get("history", [])
    except Exception:
        return JsonResponse({"status": "error", "message": "Invalid JSON"}, status=400)

    if not message:
        return JsonResponse({"status": "error", "message": "message 필드 필요"}, status=400)

    user = _get_user()
    transactions = list(user.transactions.all())

    try:
        reply = services.chatbot_reply(message, transactions, user, history)
    except AIServiceError as e:
        return _ai_error_response(e)

    return JsonResponse({
        "status": "success",
        "ai_engine": "Claude",
        "reply": reply,
    }, json_dumps_params={"ensure_ascii": False, "indent": 2})
