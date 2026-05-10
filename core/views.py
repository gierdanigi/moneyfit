"""
MoneyFit 뷰
- 인증 생략, DEMO_USER_ID 하드코딩
- AI 기능은 모두 실제 Claude API 사용
- API 키 없거나 호출 실패 시 친절한 에러 페이지 표시
"""
from datetime import date, timedelta
from django.conf import settings
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import UserProfile, Budget, Quest
from .mock_data import setup_demo_data
from . import services
from .services import AIServiceError


def _get_user():
    user = UserProfile.objects.filter(id=settings.DEMO_USER_ID).first()
    if not user:
        user = setup_demo_data()
    return user


def _ai_error_context(error_message):
    """AI 에러 페이지에 전달할 컨텍스트"""
    return {
        "error_message": str(error_message),
        "ai_available": settings.AI_AVAILABLE,
    }


# ============================================================
# 1. 메인 대시보드 (AI 불필요)
# ============================================================
def dashboard(request):
    user = _get_user()
    account = user.accounts.first()

    today = timezone.now()
    month_start = today.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    month_txs = user.transactions.filter(date__gte=month_start)

    monthly_expense = sum(abs(t.amount) for t in month_txs if t.tx_type == "expense")
    monthly_income = sum(t.amount for t in month_txs if t.tx_type == "income")

    this_month_str = today.strftime("%Y-%m")
    budget = Budget.objects.filter(user=user, month=this_month_str).first()
    budget_remaining = (budget.total_target - monthly_expense) if budget else None
    budget_pct = int((monthly_expense / budget.total_target) * 100) if budget else 0

    recent_txs = user.transactions.all()[:20]
    active_quests = user.quests.filter(status="in_progress").count()

    context = {
        "user": user,
        "account": account,
        "monthly_expense": monthly_expense,
        "monthly_income": monthly_income,
        "budget": budget,
        "budget_remaining": budget_remaining,
        "budget_pct": budget_pct,
        "recent_txs": recent_txs,
        "active_quests": active_quests,
        "ai_available": settings.AI_AVAILABLE,
    }
    return render(request, "dashboard.html", context)


# ============================================================
# 2. AI 소비패턴 분석 (AI 필수)
# ============================================================
def analysis(request):
    user = _get_user()
    transactions = list(user.transactions.all())

    try:
        analysis_result = services.analyze_spending_pattern(transactions)
        time_pattern = services.analyze_time_pattern(transactions)
        month_compare = services.analyze_month_compare(transactions)
        consumer_type = services.diagnose_consumer_type(transactions)
        simulation = services.simulate_saving(transactions)
    except AIServiceError as e:
        return render(request, "ai_error.html", _ai_error_context(e))

    context = {
        "user": user,
        "analysis": analysis_result,
        "time_pattern": time_pattern,
        "month_compare": month_compare,
        "consumer_type": consumer_type,
        "simulation": simulation,
        "ai_available": settings.AI_AVAILABLE,
    }
    return render(request, "analysis.html", context)


# ============================================================
# 3. 예산 설정 (AI 불필요)
# ============================================================
def budget_view(request):
    user = _get_user()
    today = date.today()
    this_month = today.strftime("%Y-%m")

    if request.method == "POST":
        monthly_income = int(request.POST.get("monthly_income", user.monthly_income))
        essential = int(request.POST.get("essential", 0))
        leisure = int(request.POST.get("leisure", 0))
        saving = int(request.POST.get("saving", 0))

        user.monthly_income = monthly_income
        user.save()

        Budget.objects.update_or_create(
            user=user, month=this_month,
            defaults={
                "total_target": essential + leisure,
                "essential": essential,
                "leisure": leisure,
                "saving": saving,
            }
        )
        messages.success(request, "예산이 저장되었습니다.")
        return redirect("budget")

    suggestion = services.suggest_budget(user.monthly_income)
    budget = Budget.objects.filter(user=user, month=this_month).first()

    today_dt = timezone.now()
    month_start = today_dt.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    month_txs = user.transactions.filter(date__gte=month_start, tx_type="expense")
    actual_spent = sum(abs(t.amount) for t in month_txs)

    context = {
        "user": user,
        "suggestion": suggestion,
        "budget": budget,
        "actual_spent": actual_spent,
        "this_month": this_month,
        "ai_available": settings.AI_AVAILABLE,
    }
    return render(request, "budget.html", context)


# ============================================================
# 4. AI 절약 가이드 (AI 필수)
# ============================================================
def guide(request):
    user = _get_user()
    transactions = list(user.transactions.all())

    try:
        guide_result = services.generate_saving_guide(user, transactions)
    except AIServiceError as e:
        return render(request, "ai_error.html", _ai_error_context(e))

    context = {
        "user": user,
        "tips": guide_result.get("tips", []),
        "ai_available": settings.AI_AVAILABLE,
    }
    return render(request, "guide.html", context)


# ============================================================
# 4-2. 일별 지출 (AI 불필요)
# ============================================================
def daily(request):
    user = _get_user()
    transactions = list(user.transactions.all())
    category_filter = request.GET.get("cat", "전체")

    daily_data = services.analyze_daily_spending(transactions, category_filter)

    context = {
        "user": user,
        "daily": daily_data,
        "ai_available": settings.AI_AVAILABLE,
    }
    return render(request, "daily.html", context)


# ============================================================
# 4-3. AI 챗봇 (AI 필수)
# ============================================================
def chatbot_view(request):
    user = _get_user()
    history = request.session.get("chat_history", [])

    if request.method == "POST":
        msg = request.POST.get("message", "").strip()
        if msg:
            transactions = list(user.transactions.all())
            history.append({"role": "user", "content": msg})
            try:
                reply = services.chatbot_reply(msg, transactions, user, history)
                history.append({"role": "assistant", "content": reply})
            except AIServiceError as e:
                history.append({
                    "role": "assistant",
                    "content": f"⚠️ AI 서비스 오류: {e}",
                })
            request.session["chat_history"] = history[-20:]
            request.session.modified = True
            return redirect("chatbot")

    context = {
        "user": user,
        "history": history,
        "ai_available": settings.AI_AVAILABLE,
    }
    return render(request, "chatbot.html", context)


@require_POST
def chatbot_clear(request):
    request.session["chat_history"] = []
    request.session.modified = True
    return redirect("chatbot")


# ============================================================
# 5. 절약 퀘스트
# ============================================================
def quests(request):
    user = _get_user()
    quest_list = user.quests.all().order_by("-created_at")

    context = {
        "user": user,
        "quests": quest_list,
        "in_progress": quest_list.filter(status="in_progress"),
        "completed": quest_list.filter(status="completed"),
        "ai_available": settings.AI_AVAILABLE,
    }
    return render(request, "quests.html", context)


@require_POST
def quest_generate(request):
    """AI가 자동으로 퀘스트 생성 (AI 필수)"""
    user = _get_user()
    transactions = list(user.transactions.all())

    try:
        result = services.generate_quests(user, transactions)
    except AIServiceError as e:
        messages.error(request, f"AI 퀘스트 생성 실패: {e}")
        return redirect("quests")

    today = date.today()
    created = 0
    for q in result.get("quests", []):
        Quest.objects.create(
            user=user,
            title=q["title"],
            description=q.get("description", ""),
            target_amount=q.get("target_amount", 0),
            current_amount=0,
            deadline=today + timedelta(days=q.get("duration_days", 7)),
            difficulty=q.get("difficulty", 2),
            reward_points=q.get("reward_points", 100),
            source="ai",
        )
        created += 1

    messages.success(request, f"AI가 새로운 퀘스트 {created}개를 생성했어요!")
    return redirect("quests")


@require_POST
def quest_create(request):
    user = _get_user()
    title = request.POST.get("title", "").strip()
    description = request.POST.get("description", "").strip()
    target_amount = int(request.POST.get("target_amount", 0) or 0)
    duration_days = int(request.POST.get("duration_days", 7))

    if not title:
        messages.error(request, "퀘스트 제목을 입력해주세요.")
        return redirect("quests")

    Quest.objects.create(
        user=user, title=title, description=description,
        target_amount=target_amount, current_amount=0,
        deadline=date.today() + timedelta(days=duration_days),
        difficulty=2, reward_points=100, source="user",
    )
    messages.success(request, "새 퀘스트를 추가했어요!")
    return redirect("quests")


@require_POST
def quest_complete(request, quest_id):
    user = _get_user()
    q = get_object_or_404(Quest, id=quest_id, user=user)
    q.status = "completed"
    q.save()
    messages.success(request, f"🎉 '{q.title}' 완료! +{q.reward_points}P 획득")
    return redirect("quests")


@require_POST
def quest_delete(request, quest_id):
    user = _get_user()
    q = get_object_or_404(Quest, id=quest_id, user=user)
    q.delete()
    messages.info(request, "퀘스트를 삭제했습니다.")
    return redirect("quests")


# ============================================================
# 데이터 리셋
# ============================================================
@require_POST
def reset_demo(request):
    setup_demo_data()
    messages.success(request, "데모 데이터를 새로 생성했어요.")
    return redirect("dashboard")


# ============================================================
# PRO 페이지
# ============================================================
def pro(request):
    user = _get_user()
    transactions = list(user.transactions.all())
    pro_data = services.get_pro_features_data(user, transactions)

    context = {
        "user": user,
        "pro_data": pro_data,
        "ai_available": settings.AI_AVAILABLE,
    }
    return render(request, "pro.html", context)


# ============================================================
# API 시연 페이지
# ============================================================
def api_demo(request):
    return render(request, "api_demo.html", {
        "ai_available": settings.AI_AVAILABLE,
    })
