"""
Claude API 서비스 모듈 (Mock 제거 버전)
- ANTHROPIC_API_KEY 필수, 없으면 AIServiceError 발생
- 모든 AI 기능은 실제 Claude API로만 동작
"""
import json
from collections import Counter
from datetime import datetime, timedelta
from django.conf import settings
from django.utils import timezone


# ============================================================
# Custom Exception
# ============================================================
class AIServiceError(Exception):
    """AI 서비스 사용 불가 또는 호출 실패"""
    pass


# ============================================================
# 거래내역 통계 추출
# ============================================================
def build_transaction_summary(transactions):
    expenses = [t for t in transactions if t.tx_type == "expense"]

    category_totals = Counter()
    for t in expenses:
        category_totals[t.category] += abs(t.amount)

    merchant_counts = Counter(t.merchant for t in expenses)
    merchant_totals = Counter()
    for t in expenses:
        merchant_totals[t.merchant] += abs(t.amount)

    time_buckets = {"새벽(0-6)": 0, "오전(6-12)": 0, "오후(12-18)": 0, "저녁(18-24)": 0}
    for t in expenses:
        h = t.date.hour
        if h < 6: time_buckets["새벽(0-6)"] += abs(t.amount)
        elif h < 12: time_buckets["오전(6-12)"] += abs(t.amount)
        elif h < 18: time_buckets["오후(12-18)"] += abs(t.amount)
        else: time_buckets["저녁(18-24)"] += abs(t.amount)

    hourly_amounts = [0] * 24
    for t in expenses:
        hourly_amounts[t.date.hour] += abs(t.amount)

    night_count = sum(1 for t in expenses if t.date.hour >= 22 or t.date.hour < 4)
    total_count = len(expenses) or 1
    night_ratio = round((night_count / total_count) * 100, 1)
    total_expense = sum(abs(t.amount) for t in expenses)

    now = timezone.now()
    this_month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    if this_month_start.month == 1:
        last_month_start = this_month_start.replace(year=this_month_start.year - 1, month=12)
    else:
        last_month_start = this_month_start.replace(month=this_month_start.month - 1)

    this_month_cat = Counter()
    last_month_cat = Counter()
    this_month_total = 0
    last_month_total = 0
    for t in expenses:
        if t.date >= this_month_start:
            this_month_cat[t.category] += abs(t.amount)
            this_month_total += abs(t.amount)
        elif t.date >= last_month_start:
            last_month_cat[t.category] += abs(t.amount)
            last_month_total += abs(t.amount)

    return {
        "total_expense": total_expense,
        "tx_count": total_count,
        "category_totals": dict(category_totals),
        "top_categories": category_totals.most_common(5),
        "frequent_merchants": merchant_counts.most_common(5),
        "merchant_totals": dict(merchant_totals),
        "night_ratio": night_ratio,
        "night_count": night_count,
        "time_buckets": time_buckets,
        "hourly_amounts": hourly_amounts,
        "this_month_cat": dict(this_month_cat),
        "last_month_cat": dict(last_month_cat),
        "this_month_total": this_month_total,
        "last_month_total": last_month_total,
    }


# ============================================================
# Claude API 호출 래퍼 (필수)
# ============================================================
def _call_claude(prompt, max_tokens=1500, fast=False, parse_json=True):
    """
    Claude API 호출. 실패 시 AIServiceError 발생.
    """
    if not settings.ANTHROPIC_API_KEY:
        raise AIServiceError(
            "ANTHROPIC_API_KEY가 설정되지 않았습니다. "
            ".env 파일 또는 환경변수에 키를 추가해주세요."
        )

    try:
        import anthropic
    except ImportError:
        raise AIServiceError(
            "anthropic 라이브러리가 설치되지 않았습니다. "
            "pip install anthropic 을 실행해주세요."
        )

    try:
        client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
        model = settings.CLAUDE_MODEL_FAST if fast else settings.CLAUDE_MODEL_MAIN
        response = client.messages.create(
            model=model,
            max_tokens=max_tokens,
            messages=[{"role": "user", "content": prompt}],
        )
        text = response.content[0].text.strip()

        if not parse_json:
            return text

        # JSON 파싱
        if text.startswith("```"):
            text = text.split("```")[1]
            if text.startswith("json"):
                text = text[4:]
            text = text.strip()
        return json.loads(text)
    except anthropic.AuthenticationError as e:
        raise AIServiceError(f"Claude API 인증 실패: API 키를 확인해주세요. ({e})")
    except anthropic.RateLimitError as e:
        raise AIServiceError(f"Claude API 호출 제한 초과: 잠시 후 다시 시도해주세요. ({e})")
    except anthropic.APIError as e:
        raise AIServiceError(f"Claude API 오류: {e}")
    except json.JSONDecodeError as e:
        raise AIServiceError(f"AI 응답 파싱 실패: {e}")
    except Exception as e:
        raise AIServiceError(f"AI 서비스 오류: {e}")


# ============================================================
# 1. 소비패턴 분석 (숫자는 코드로 계산, AI는 해석만)
# ============================================================
def analyze_spending_pattern(transactions):
    """
    하이브리드 방식:
    - 숫자(카테고리 합계, 비율, 가맹점 빈도)는 Python 코드가 정확하게 계산
    - AI는 진단 메시지와 인사이트만 생성 (숫자 직접 계산 X)
    """
    summary = build_transaction_summary(transactions)
    total = summary["total_expense"]

    # === 숫자는 코드로 정확하게 계산 ===
    top_categories = []
    for name, amount in summary["top_categories"]:
        pct = round((amount / total) * 100, 1) if total else 0
        top_categories.append({
            "name": name,
            "amount": amount,         # 정확한 숫자
            "percentage": pct,        # 정확한 비율
        })

    # 충동구매 의심: 60일간 5회 이상 결제한 가맹점 (쇼핑/배달 카테고리)
    impulse_warning = []
    for merchant, count in summary["frequent_merchants"]:
        if count >= 5:
            merchant_total = summary["merchant_totals"].get(merchant, 0)
            impulse_warning.append({
                "merchant": merchant,
                "count": count,
                "total": merchant_total,
                "reason": f"60일간 {count}회 결제 — 반복 구매 패턴",
            })
    impulse_warning = impulse_warning[:3]

    # === AI는 진단 한 줄 + 인사이트 4개만 생성 ===
    # (숫자는 이미 계산해서 넘김 → AI가 다시 계산 안 함)
    cat_str = ", ".join([f"{c['name']} {c['amount']:,}원({c['percentage']}%)" for c in top_categories])
    impulse_str = ", ".join([f"{w['merchant']} {w['count']}회/{w['total']:,}원" for w in impulse_warning]) if impulse_warning else "없음"

    prompt = f"""당신은 친근한 톤의 개인 금융 분석 코치입니다.
아래는 사용자의 60일치 소비 데이터입니다. 이미 모든 숫자는 정확하게 계산되어 있습니다.
당신은 **숫자를 직접 계산하지 말고**, 주어진 데이터를 해석하여 진단과 인사이트만 작성해주세요.

[정확하게 계산된 데이터 — 그대로 사용]
- 총 지출: {total:,}원 (60일간)
- 월평균 지출: {total // 2:,}원
- 거래 건수: {summary['tx_count']}건
- 카테고리 TOP: {cat_str}
- 충동구매 의심: {impulse_str}
- 야간(22-03시) 결제 비율: {summary['night_ratio']}%
- 시간대별 지출: {summary['time_buckets']}

[작성 규칙]
1. 숫자를 인용할 때는 위 데이터의 정확한 값만 사용 (어림잡거나 반올림하지 말기)
2. 따뜻하고 응원하는 톤 (절대 비난하지 않기)
3. 구체적이고 실천 가능한 조언

[JSON으로만 응답 — 다른 설명 없이]
{{
  "diagnosis": "한 줄 진단 (예: '60일간 {total:,}원 사용·야간 결제 {summary['night_ratio']}%·반복 결제 패턴 감지' 같은 형태)",
  "insights": [
    "인사이트1 (위 숫자를 정확히 인용)",
    "인사이트2 (구체적 조언)",
    "인사이트3 (실천 가능한 액션)",
    "인사이트4 (응원의 메시지)"
  ]
}}"""

    ai_result = _call_claude(prompt, max_tokens=1500)

    # AI 응답 + 코드로 계산한 정확한 숫자 결합
    return {
        "diagnosis": ai_result.get("diagnosis", f"60일간 {total:,}원 사용 · 야간 결제 {summary['night_ratio']}%"),
        "top_categories": top_categories,           # 코드 계산값
        "impulse_warning": impulse_warning,         # 코드 계산값
        "insights": ai_result.get("insights", []),  # AI 생성값
    }


# ============================================================
# 2. 시간대별 소비 패턴 분석 (계산 기반 - AI 불필요)
# ============================================================
def analyze_time_pattern(transactions):
    summary = build_transaction_summary(transactions)
    hourly = summary["hourly_amounts"]
    max_hour_amount = max(hourly) if max(hourly) > 0 else 1

    bars = []
    labels = ["0시", "4시", "8시", "12시", "16시", "20시"]
    for i in range(6):
        start = i * 4
        end = start + 4
        amount = sum(hourly[start:end])
        bars.append({
            "label": labels[i],
            "amount": amount,
            "height_pct": int((amount / max_hour_amount) * 100) if max_hour_amount else 0,
            "is_peak": False,
            "is_danger": (start >= 20 or start < 4),
        })

    if bars:
        max_idx = max(range(len(bars)), key=lambda i: bars[i]["amount"])
        bars[max_idx]["is_peak"] = True

    night_total = summary["time_buckets"].get("새벽(0-6)", 0)
    night_pct = round((night_total / summary["total_expense"] * 100), 1) if summary["total_expense"] else 0

    if night_pct > 20:
        msg = f"새벽 시간대 지출이 {night_pct}%로 높아요. 충동구매 가능성을 점검해보세요."
    elif night_pct > 10:
        msg = f"새벽 지출이 {night_pct}% 정도 발생하고 있어요."
    else:
        msg = f"새벽 시간대 지출은 {night_pct}%로 안정적이에요."

    return {
        "bars": bars,
        "night_pct": night_pct,
        "message": msg,
    }


# ============================================================
# 3. 지난 달 대비 증감 (계산 기반)
# ============================================================
def analyze_month_compare(transactions):
    summary = build_transaction_summary(transactions)
    this_m = summary["this_month_cat"]
    last_m = summary["last_month_cat"]

    all_cats = set(this_m.keys()) | set(last_m.keys())
    rows = []
    for cat in all_cats:
        this_amt = this_m.get(cat, 0)
        last_amt = last_m.get(cat, 0)
        if last_amt > 0:
            pct = round(((this_amt - last_amt) / last_amt) * 100, 1)
        elif this_amt > 0:
            pct = 100.0
        else:
            continue
        rows.append({
            "category": cat,
            "this_amount": this_amt,
            "last_amount": last_amt,
            "diff_pct": pct,
            "is_up": pct > 0,
        })

    rows.sort(key=lambda r: abs(r["diff_pct"]), reverse=True)

    total_diff_pct = 0
    if summary["last_month_total"] > 0:
        total_diff_pct = round(
            ((summary["this_month_total"] - summary["last_month_total"]) / summary["last_month_total"]) * 100, 1
        )

    return {
        "rows": rows[:5],
        "this_month_total": summary["this_month_total"],
        "last_month_total": summary["last_month_total"],
        "total_diff_pct": total_diff_pct,
    }


# ============================================================
# 4. 소비 MBTI 진단 (계산 기반 - 재현성 위해)
# ============================================================
def diagnose_consumer_type(transactions):
    summary = build_transaction_summary(transactions)
    cat = summary["category_totals"]
    total = summary["total_expense"] or 1

    impulsive_score = min(100, summary["night_ratio"] * 3)
    planned_score = 100 - impulsive_score

    daily_avg = summary["total_expense"] / 60
    if daily_avg < 30000:
        spending_score = 30
    elif daily_avg < 60000:
        spending_score = 60
    else:
        spending_score = 85
    saving_score = 100 - spending_score

    experience_cats = (cat.get("여가", 0) + cat.get("카페", 0) + cat.get("식비", 0) + cat.get("배달", 0))
    material_cats = (cat.get("쇼핑", 0) + cat.get("구독", 0))
    if material_cats > experience_cats * 1.3:
        material_score = 75
    elif experience_cats > material_cats * 1.3:
        material_score = 30
    else:
        material_score = 50
    experience_score = 100 - material_score

    used_cats = sum(1 for v in cat.values() if v > 50000)
    if used_cats <= 3:
        focused_score = 75
    elif used_cats <= 5:
        focused_score = 55
    else:
        focused_score = 30
    diverse_score = 100 - focused_score

    type_code = ""
    type_code += "I" if impulsive_score > 50 else "P"
    type_code += "E" if spending_score > 50 else "S"
    type_code += "M" if material_score > 50 else "F"
    type_code += "C" if focused_score > 50 else "D"

    type_db = {
        "IEMC": {"name": "야간의 충동구매러", "emoji": "🌙",
                 "desc": "새벽 SNS와 라이브 방송에 약한 타입! 쇼핑앱 알림을 끄는 것부터 시작해보세요.",
                 "traits": ["충동적", "쇼핑러", "야간형"]},
        "PSFD": {"name": "다재다능한 절약왕", "emoji": "👑",
                 "desc": "계획적이고 다양한 경험을 즐기면서도 절약하는 균형 잡힌 타입이에요!",
                 "traits": ["계획형", "절약가", "균형감"]},
        "PSMC": {"name": "현명한 소비전략가", "emoji": "🎯",
                 "desc": "필요한 것만 신중하게 사는 타입. 가성비 분석에 능해요.",
                 "traits": ["전략형", "신중함", "집중력"]},
        "IEFD": {"name": "경험 컬렉터", "emoji": "🎨",
                 "desc": "맛집·카페·취미 등 다양한 경험에 투자하는 타입. 추억은 남지만 통장은 가벼워요.",
                 "traits": ["경험러", "다양성", "즉흥적"]},
        "PEFD": {"name": "라이프스타일 큐레이터", "emoji": "✨",
                 "desc": "계획적으로 다양한 경험을 추구하는 트렌디한 타입이에요.",
                 "traits": ["계획형", "트렌디", "경험러"]},
        "ISMC": {"name": "타깃팅 쇼퍼", "emoji": "🛍️",
                 "desc": "특정 브랜드/카테고리에 충성도가 높은 집중 소비형 타입.",
                 "traits": ["충성도", "집중력", "브랜드"]},
        "PSFC": {"name": "단정한 라이프러", "emoji": "🌿",
                 "desc": "정해진 루틴으로 안정적이고 절약하는 미니멀한 소비 타입.",
                 "traits": ["미니멀", "루틴", "절약가"]},
        "IEMD": {"name": "트렌드 헌터", "emoji": "🎉",
                 "desc": "유행하는 모든 것에 관심! 충동적으로 다양하게 소비하는 활발한 타입.",
                 "traits": ["트렌디", "충동적", "활발함"]},
    }

    default = {
        "name": "균형 잡힌 소비자", "emoji": "⚖️",
        "desc": "특별한 편향 없이 균형 잡힌 소비 패턴을 보이는 타입이에요.",
        "traits": ["균형형", "안정적", "표준"],
    }
    type_info = type_db.get(type_code, default)

    return {
        "code": type_code,
        "name": type_info["name"],
        "emoji": type_info["emoji"],
        "desc": type_info["desc"],
        "traits": type_info["traits"],
        "scores": {
            "axis1": {"left": "계획형", "right": "충동형", "left_pct": round(planned_score), "right_pct": round(impulsive_score)},
            "axis2": {"left": "절약형", "right": "소비형", "left_pct": round(saving_score), "right_pct": round(spending_score)},
            "axis3": {"left": "경험형", "right": "물질형", "left_pct": round(experience_score), "right_pct": round(material_score)},
            "axis4": {"left": "분산형", "right": "집중형", "left_pct": round(diverse_score), "right_pct": round(focused_score)},
        },
    }


# ============================================================
# 5. 절약 시뮬레이션 (계산 기반)
# ============================================================
def simulate_saving(transactions):
    summary = build_transaction_summary(transactions)
    monthly_avg = summary["total_expense"] / 2

    cat = summary["category_totals"]
    suggestions = []

    if cat.get("배달", 0) > 0:
        monthly = cat["배달"] / 2
        suggestions.append({"category": "배달", "current": int(monthly), "saving": int(monthly * 0.4), "method": "주 1회 직접 픽업/요리"})
    if cat.get("카페", 0) > 0:
        monthly = cat["카페"] / 2
        suggestions.append({"category": "카페", "current": int(monthly), "saving": int(monthly * 0.5), "method": "텀블러 + 사무실 커피머신"})
    if cat.get("쇼핑", 0) > 0 and summary["night_ratio"] > 15:
        monthly = cat["쇼핑"] / 2
        suggestions.append({"category": "쇼핑", "current": int(monthly), "saving": int(monthly * 0.3), "method": "야간 쇼핑앱 알림 차단"})
    if cat.get("구독", 0) > 0:
        monthly = cat["구독"] / 2
        suggestions.append({"category": "구독", "current": int(monthly), "saving": int(monthly * 0.4), "method": "안 쓰는 구독 해지"})

    suggestions.sort(key=lambda x: x["saving"], reverse=True)
    suggestions = suggestions[:4]

    monthly_save = sum(s["saving"] for s in suggestions)
    return {
        "monthly_save": monthly_save,
        "six_month_save": monthly_save * 6,
        "one_year_save": monthly_save * 12,
        "suggestions": suggestions,
        "current_monthly": int(monthly_avg),
    }


# ============================================================
# 6. 절약 가이드라인 (숫자는 코드, AI는 액션 제안)
# ============================================================
def generate_saving_guide(user, transactions):
    summary = build_transaction_summary(transactions)
    monthly_avg = int(summary["total_expense"] / 2)

    # 카테고리별 월평균 정확한 계산
    cat_monthly = {k: int(v / 2) for k, v in summary["category_totals"].items()}
    cat_summary = "\n".join([f"  - {k}: 월 {v:,}원" for k, v in sorted(cat_monthly.items(), key=lambda x: -x[1])[:6]])

    # 자주 가는 가맹점 (60일 기준)
    merchant_summary = "\n".join([f"  - {m}: {c}회" for m, c in summary["frequent_merchants"][:5]])

    prompt = f"""당신은 친근한 절약 코치입니다.
사용자의 정확한 소비 데이터를 보고 실천 가능한 절약 가이드 5가지를 JSON으로만 응답해주세요.

[사용자 정보 — 정확한 숫자 그대로 사용]
- 월수입: {user.monthly_income:,}원
- 월평균 총지출: {monthly_avg:,}원
- 카테고리별 월평균:
{cat_summary}
- 자주 가는 가맹점 (60일):
{merchant_summary}

[작성 규칙]
1. 숫자 인용 시 위 데이터의 정확한 값만 사용 (어림잡지 말기)
2. 'expected_saving'은 현실적으로 추정 (예: 카페 월 5만원 쓰면 → "월 2-3만원" 정도)
3. action은 구체적이고 실천 가능한 행동
4. 따뜻하고 응원하는 톤

[JSON 형식 — 다른 설명 없이 JSON만]
{{"tips": [
  {{"title": "...", "action": "구체적 행동", "expected_saving": "월 X만원"}},
  ...정확히 5개
]}}"""
    return _call_claude(prompt, max_tokens=1500)


# ============================================================
# 7. AI 퀘스트 자동 생성 (Claude API 필수)
# ============================================================
def generate_quests(user, transactions):
    summary = build_transaction_summary(transactions)

    prompt = f"""당신은 게임 디자이너 + 절약 코치입니다.
사용자의 소비 데이터로 절약 퀘스트 3개를 JSON으로만 응답해주세요.

[데이터]
- 카테고리별 60일 지출: {summary['category_totals']}
- 자주 가는 가맹점: {summary['frequent_merchants']}
- 야간 결제 비율: {summary['night_ratio']}%

응답 JSON 형식:
{{"quests": [
  {{"title": "...", "description": "...", "target_amount": 숫자(0이면 무지출 챌린지), "duration_days": 7|14|30, "difficulty": 1|2|3, "reward_points": 100~250}},
  ...총 3개
]}}"""
    return _call_claude(prompt, max_tokens=1200)


# ============================================================
# 8. 예산 자동 추천 (계산 기반)
# ============================================================
def suggest_budget(monthly_income):
    return {
        "essential": int(monthly_income * 0.5),
        "leisure": int(monthly_income * 0.3),
        "saving": int(monthly_income * 0.2),
        "rule": "50/30/20",
        "description": "필수지출 50% / 여가·자기계발 30% / 저축 20%",
    }


# ============================================================
# 9. 일별 지출 분석 (계산 기반)
# ============================================================
def analyze_daily_spending(transactions, category_filter=None):
    expenses = [t for t in transactions if t.tx_type == "expense"]
    if category_filter and category_filter != "전체":
        expenses = [t for t in expenses if t.category == category_filter]

    now = timezone.now()
    today = now.date()

    daily_amounts = {}
    for t in expenses:
        d = t.date.date()
        daily_amounts[d] = daily_amounts.get(d, 0) + abs(t.amount)

    recent_14_days = []
    for i in range(13, -1, -1):
        d = today - timedelta(days=i)
        amount = daily_amounts.get(d, 0)
        recent_14_days.append({
            "date": d,
            "label": d.strftime("%m/%d"),
            "weekday": ["월", "화", "수", "목", "금", "토", "일"][d.weekday()],
            "amount": amount,
            "is_weekend": d.weekday() >= 5,
        })

    recent_30_total = sum(amount for d, amount in daily_amounts.items() if (today - d).days < 30)
    prev_30_total = sum(amount for d, amount in daily_amounts.items() if 30 <= (today - d).days < 60)

    recent_30_avg = recent_30_total // 30 if recent_30_total else 0
    prev_30_avg = prev_30_total // 30 if prev_30_total else 0

    if prev_30_avg > 0:
        change_pct = round(((recent_30_avg - prev_30_avg) / prev_30_avg) * 100, 1)
    else:
        change_pct = 0

    today_spent = daily_amounts.get(today, 0)
    if recent_30_avg > 0:
        today_vs_avg_pct = round((today_spent / recent_30_avg - 1) * 100, 1)
    else:
        today_vs_avg_pct = 0

    max_daily = max((d["amount"] for d in recent_14_days), default=1)
    if max_daily == 0:
        max_daily = 1
    for d in recent_14_days:
        d["height_pct"] = int((d["amount"] / max_daily) * 100)
        d["is_above_avg"] = d["amount"] > recent_30_avg

    all_categories = ["전체", "식비", "배달", "카페", "쇼핑", "교통", "여가", "구독"]

    if change_pct > 20:
        comment = f"최근 30일 평균이 이전보다 {change_pct}% 늘었어요. 어떤 변화가 있었는지 확인해보세요."
    elif change_pct < -10:
        comment = f"잘하고 있어요! 최근 30일 평균이 {abs(change_pct)}% 줄었어요. 👏"
    else:
        comment = f"최근 30일 지출이 이전과 비슷한 수준이에요 ({change_pct:+}%)."

    if today_vs_avg_pct > 50:
        comment += f" 다만 오늘은 평균보다 {today_vs_avg_pct}% 많이 썼네요."

    return {
        "category_filter": category_filter or "전체",
        "all_categories": all_categories,
        "recent_14_days": recent_14_days,
        "today_spent": today_spent,
        "today_vs_avg_pct": today_vs_avg_pct,
        "recent_30_avg": recent_30_avg,
        "prev_30_avg": prev_30_avg,
        "change_pct": change_pct,
        "max_daily": max_daily,
        "ai_comment": comment,
    }


# ============================================================
# 10. AI 챗봇 (Claude API 필수)
# ============================================================
def chatbot_reply(user_message, transactions, user, history=None):
    if not settings.ANTHROPIC_API_KEY:
        raise AIServiceError(
            "ANTHROPIC_API_KEY가 설정되지 않았습니다. "
            ".env 파일 또는 환경변수에 키를 추가해주세요."
        )

    summary = build_transaction_summary(transactions)
    total_expense = summary["total_expense"]
    monthly_avg = int(total_expense / 2)

    # 카테고리별 60일 / 월평균 정확히 계산 (AI가 헷갈리지 않도록 명시)
    cat_60d = summary["category_totals"]
    cat_lines = []
    for k, v in sorted(cat_60d.items(), key=lambda x: -x[1]):
        cat_lines.append(f"  - {k}: 60일간 {v:,}원, 월평균 {v//2:,}원")
    cat_summary = "\n".join(cat_lines)

    # 가맹점별 60일 합계
    merchant_lines = []
    for m, c in summary["frequent_merchants"][:5]:
        m_total = summary["merchant_totals"].get(m, 0)
        merchant_lines.append(f"  - {m}: 60일간 {c}회, 합계 {m_total:,}원")
    merchant_summary = "\n".join(merchant_lines)

    system_context = f"""당신은 친근한 개인 금융 코치 챗봇입니다.
사용자의 소비 데이터를 보고 짧고 따뜻하게 한국어로 답변해주세요. 답변은 2~4문장 이내.

[중요: 숫자 정확성]
- 아래 데이터의 숫자를 정확하게 그대로 인용하세요
- 절대 어림잡거나 반올림하거나 다시 계산하지 마세요
- "약", "대략" 같은 표현 금지 — 정확한 값을 그대로 사용
- 카테고리 합계 질문이면 "60일간"인지 "월평균"인지 명확히 구분

[사용자 정보]
- 이름: {user.name}
- 월수입: {user.monthly_income:,}원
- 60일 총지출: {total_expense:,}원
- 월평균 지출: {monthly_avg:,}원
- 야간(22-03시) 결제 비율: {summary['night_ratio']}%

[카테고리별 지출 — 이 숫자만 사용]
{cat_summary}

[자주 가는 가맹점 — 이 숫자만 사용]
{merchant_summary}

[답변 스타일]
- 따뜻하고 응원하는 톤 (비난 금지)
- 이모지 1-2개 적절히 사용
- 구체적인 숫자 인용 시 위 데이터 그대로 (어림잡기 금지)
"""

    try:
        import anthropic
        client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
        messages = []
        if history:
            for h in history[-6:]:
                messages.append({"role": h["role"], "content": h["content"]})
        messages.append({"role": "user", "content": user_message})

        response = client.messages.create(
            model=settings.CLAUDE_MODEL_FAST,
            max_tokens=400,
            system=system_context,
            messages=messages,
        )
        return response.content[0].text.strip()
    except anthropic.AuthenticationError as e:
        raise AIServiceError(f"Claude API 인증 실패: API 키를 확인해주세요. ({e})")
    except anthropic.RateLimitError as e:
        raise AIServiceError(f"Claude API 호출 제한 초과: 잠시 후 다시 시도해주세요. ({e})")
    except anthropic.APIError as e:
        raise AIServiceError(f"Claude API 오류: {e}")
    except Exception as e:
        raise AIServiceError(f"챗봇 응답 생성 실패: {e}")


# ============================================================
# 11. AI 카테고리 자동 분류 (하이브리드: 규칙 + Claude)
# ============================================================
MERCHANT_CATEGORY_RULES = [
    (["스타벅스", "투썸", "이디야", "메가커피", "폴 바셋", "할리스", "공차", "탐앤탐스", "빽다방", "컴포즈"], "카페"),
    (["배달의민족", "배민", "쿠팡이츠", "요기요", "배달통"], "배달"),
    (["이마트24", "GS25", "CU", "세븐일레븐", "미니스톱"], "식비"),
    (["김밥천국", "백반", "분식", "한솥", "본죽", "맘스터치", "롯데리아", "맥도날드", "버거킹", "KFC"], "식비"),
    (["쿠팡", "11번가", "G마켓", "옥션", "위메프", "티몬", "네이버쇼핑", "SSG", "롯데온"], "쇼핑"),
    (["무신사", "ZARA", "유니클로", "H&M", "탑텐", "스파오", "에잇세컨즈"], "쇼핑"),
    (["올리브영", "다이소", "아트박스", "ABC마트"], "쇼핑"),
    (["티머니", "지하철", "버스", "택시", "카카오T", "우티", "쏘카", "그린카"], "교통"),
    (["GS칼텍스", "SK주유소", "S-OIL", "현대오일뱅크"], "교통"),
    (["CGV", "메가박스", "롯데시네마", "PC방", "노래방", "볼링", "당구"], "여가"),
    (["넷플릭스", "유튜브", "쿠팡 와우", "스포티파이", "멜론", "지니", "왓챠", "디즈니플러스", "티빙", "웨이브"], "구독"),
    (["약국", "병원", "의원", "치과", "한의원", "동물병원"], "의료"),
    (["관리비", "전기요금", "수도", "가스", "통신", "KT", "SKT", "LG U+"], "주거"),
]


def _rule_based_categorize(merchant):
    if not merchant:
        return "기타"
    merchant_lower = merchant.lower()
    for keywords, category in MERCHANT_CATEGORY_RULES:
        for kw in keywords:
            if kw.lower() in merchant_lower or kw in merchant:
                return category
    return None


def categorize_transactions_ai(merchants_list):
    if not merchants_list:
        return {}

    # 1단계: 규칙 기반
    result = {}
    unknown = []
    for m in merchants_list:
        cat = _rule_based_categorize(m)
        if cat:
            result[m] = cat
        else:
            unknown.append(m)

    # 2단계: 모르는 것만 Claude
    if unknown:
        prompt = f"""당신은 한국 가맹점명을 카테고리로 분류하는 전문가입니다.
다음 가맹점들을 보고 각각의 카테고리를 JSON으로만 답변해주세요. 다른 설명 없이.

[가능한 카테고리]
식비, 배달, 카페, 쇼핑, 교통, 여가, 구독, 의료, 주거, 기타

[가맹점]
{unknown}

[예시 응답 형식]
{{"가맹점명1": "카테고리", "가맹점명2": "카테고리", ...}}"""
        try:
            ai_result = _call_claude(prompt, max_tokens=800, fast=True)
            if isinstance(ai_result, dict):
                result.update(ai_result)
        except AIServiceError:
            # 규칙 기반 분류만 한 결과는 그대로 반환, 나머지는 기타
            pass

        # 분류 안 된 것은 기타
        for m in unknown:
            if m not in result:
                result[m] = "기타"

    return result


# ============================================================
# 12. 라벨링되지 않은 raw 거래내역 (시연용)
# ============================================================
def get_unlabeled_transactions(transactions, limit=15):
    raw_data = []
    for t in transactions[:limit]:
        raw_data.append({
            "transaction_id": f"TX{t.id:06d}",
            "date": t.date.isoformat(),
            "amount": t.amount,
            "merchant_name": t.merchant,
            "category": None,
            "raw_description": f"{t.merchant} 결제",
        })
    return raw_data


# ============================================================
# 13. 확장 모델 (PRO) 더미 데이터
# ============================================================
def get_pro_features_data(user, transactions):
    summary = build_transaction_summary(transactions)
    return {
        "family_share": {
            "members": [
                {"name": "홍길동 (나)", "role": "본인", "monthly_spent": int(summary["total_expense"] / 2), "color": "#028090"},
                {"name": "홍여동", "role": "여동생", "monthly_spent": 1850000, "color": "#A855F7"},
                {"name": "홍부모", "role": "부모님", "monthly_spent": 2400000, "color": "#F59E0B"},
            ],
            "shared_budget": 8000000,
            "total_spent": int(summary["total_expense"] / 2) + 1850000 + 2400000,
        },
        "couple_share": {
            "partner_name": "김연인",
            "data_visibility": "지출 카테고리 / 월 합계만 공유",
            "joint_account_balance": 3500000,
            "this_month_joint": 850000,
            "shared_goal": {
                "title": "유럽 여행 자금",
                "target": 5000000,
                "current": 1850000,
            },
        },
        "stock_ai": {
            "portfolio_value": 8500000,
            "today_change_pct": 2.3,
            "ai_recommendation": "현재 포트폴리오는 IT 비중이 65%로 높아요. 분산 투자를 위해 헬스케어/소비재 비중을 늘리는 것을 검토해보세요.",
            "watchlist": [
                {"name": "삼성전자", "change_pct": 1.2},
                {"name": "SK하이닉스", "change_pct": -0.8},
                {"name": "카카오", "change_pct": 3.1},
            ],
        },
        "premium_chatbot": {
            "features": [
                "월 무제한 대화 (무료: 일 10회 제한)",
                "심층 재무 분석 리포트 (월 1회 PDF)",
                "1:1 맞춤 절세 가이드",
                "투자 포트폴리오 AI 코칭",
            ],
            "price": "월 9,900원",
        },
    }
