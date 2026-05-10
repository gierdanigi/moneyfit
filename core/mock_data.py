"""
Mock 거래내역 생성기 - 시연용 60일치 가짜 데이터
"""
import random
from datetime import datetime, timedelta
from django.utils import timezone


# 가맹점 풀 (카테고리별)
MERCHANTS = {
    "식비": [("이마트24", 3500, 12000), ("CU", 2500, 8000), ("GS25", 3000, 9000),
            ("백반집", 8000, 12000), ("김밥천국", 5000, 9000)],
    "배달": [("배달의민족", 12000, 35000), ("쿠팡이츠", 13000, 32000),
            ("요기요", 11000, 28000)],
    "카페": [("스타벅스", 4500, 7500), ("투썸플레이스", 4800, 8000),
            ("이디야", 3500, 5500), ("메가커피", 2500, 4000),
            ("폴 바셋", 5000, 8500)],
    "쇼핑": [("쿠팡", 15000, 80000), ("무신사", 30000, 120000),
            ("올리브영", 12000, 45000), ("ZARA", 50000, 150000),
            ("11번가", 20000, 60000), ("네이버쇼핑", 18000, 70000)],
    "교통": [("티머니", 1500, 1500), ("카카오T", 8000, 18000),
            ("우티", 10000, 22000), ("지하철", 1400, 1400)],
    "여가": [("CGV", 14000, 14000), ("메가박스", 14000, 14000),
            ("PC방", 4000, 12000), ("노래방", 15000, 30000)],
    "구독": [("넷플릭스", 17000, 17000), ("유튜브 프리미엄", 14900, 14900),
            ("쿠팡 와우", 7890, 7890), ("스포티파이", 10900, 10900)],
    "의료": [("약국", 5000, 25000), ("OO 의원", 8500, 30000)],
    "주거": [("관리비", 180000, 250000), ("전기요금", 25000, 65000)],
}

# 충동구매 패턴: 야간 시간대에 쇼핑이 몰리도록
NIGHT_HOURS = [22, 23, 0, 1, 2, 3]


def generate_transactions(user, days=60):
    """
    user를 위해 days일치 거래내역 생성
    - 매일 1~5건의 지출
    - 월 1회 급여 입금
    - 충동구매 패턴 (야간 쇼핑) 일부 포함
    """
    from .models import Transaction

    Transaction.objects.filter(user=user).delete()

    txs = []
    now = timezone.now()

    # 60일치 일별로 거래 생성
    for day_offset in range(days, 0, -1):
        day = now - timedelta(days=day_offset)
        num_tx = random.randint(1, 5)

        for _ in range(num_tx):
            # 야간 충동구매 30% 확률 → 쇼핑 또는 배달
            if random.random() < 0.30:
                hour = random.choice(NIGHT_HOURS)
                category = random.choice(["쇼핑", "배달"])
            else:
                hour = random.randint(7, 21)
                category = random.choice(list(MERCHANTS.keys()))

            minute = random.randint(0, 59)
            tx_time = day.replace(hour=hour, minute=minute, second=0, microsecond=0)

            merchants = MERCHANTS[category]
            merchant_name, min_amt, max_amt = random.choice(merchants)
            amount = -random.randint(min_amt, max_amt)

            txs.append(Transaction(
                user=user,
                date=tx_time,
                amount=amount,
                category=category,
                merchant=merchant_name,
                tx_type="expense",
            ))

        # 매월 25일 급여 입금
        if day.day == 25 and not any(
            t.date.date() == day.date() and t.tx_type == "income" for t in txs
        ):
            txs.append(Transaction(
                user=user,
                date=day.replace(hour=9, minute=0, second=0, microsecond=0),
                amount=user.monthly_income,
                category="급여",
                merchant="(주) 머니핏컴퍼니",
                tx_type="income",
            ))

    Transaction.objects.bulk_create(txs)
    return len(txs)


def setup_demo_data():
    """초기 시연 데이터 세팅"""
    from django.conf import settings
    from .models import UserProfile, Account, Budget, Quest
    from datetime import date, timedelta

    user, _ = UserProfile.objects.get_or_create(
        id=settings.DEMO_USER_ID,
        defaults={"name": "홍길동", "monthly_income": 3000000, "saving_goal": 500000},
    )

    Account.objects.filter(user=user).delete()
    Account.objects.create(user=user, bank_name="머니핏뱅크",
                           account_number="123-456-789012", balance=1250000)

    # 60일치 거래내역
    generate_transactions(user, days=60)

    # 이번 달 예산
    this_month = date.today().strftime("%Y-%m")
    Budget.objects.update_or_create(
        user=user, month=this_month,
        defaults={
            "total_target": 2000000,
            "essential": 1500000,
            "leisure": 900000,
            "saving": 600000,
        }
    )

    # 샘플 퀘스트 3개
    Quest.objects.filter(user=user).delete()
    today = date.today()
    Quest.objects.create(
        user=user, title="배달앱 일주일 휴식 챌린지",
        description="이번 주 배달비로 5만원 지출 — AI 추천 챌린지",
        target_amount=0, current_amount=0,
        deadline=today + timedelta(days=7),
        difficulty=3, reward_points=150, source="ai",
    )
    Quest.objects.create(
        user=user, title="카페 지출 1만원 이하",
        description="주간 카페 지출을 1만원 이내로 유지",
        target_amount=10000, current_amount=4500,
        deadline=today + timedelta(days=5),
        difficulty=2, reward_points=100, source="ai",
    )
    Quest.objects.create(
        user=user, title="주말 무지출 데이",
        description="이번 달 무지출 주말 4회 달성",
        target_amount=4, current_amount=2,
        deadline=today + timedelta(days=14),
        difficulty=1, reward_points=200, source="user",
    )

    return user
