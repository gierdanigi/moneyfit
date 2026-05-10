"""
MoneyFit 데이터 모델
- 인증 생략, DEMO_USER_ID(1) 하드코딩으로 시연
"""
from django.db import models


class UserProfile(models.Model):
    """시연용 사용자 프로필"""
    name = models.CharField(max_length=50, default="홍길동")
    monthly_income = models.PositiveIntegerField(default=3000000, help_text="월 실수령액(원)")
    saving_goal = models.PositiveIntegerField(default=500000, help_text="저축 목표(원)")

    def __str__(self):
        return f"{self.name} (월수입 {self.monthly_income:,}원)"


class Account(models.Model):
    """계좌 정보 (Mock)"""
    user = models.ForeignKey(UserProfile, on_delete=models.CASCADE, related_name="accounts")
    bank_name = models.CharField(max_length=30, default="머니핏뱅크")
    account_number = models.CharField(max_length=30, default="123-456-789012")
    balance = models.PositiveIntegerField(default=1250000, help_text="현재 잔액(원)")

    def __str__(self):
        return f"{self.bank_name} {self.account_number} ({self.balance:,}원)"


class Transaction(models.Model):
    """거래 내역"""
    CATEGORY_CHOICES = [
        ("식비", "식비"),
        ("배달", "배달"),
        ("카페", "카페"),
        ("쇼핑", "쇼핑"),
        ("교통", "교통"),
        ("여가", "여가"),
        ("구독", "구독"),
        ("의료", "의료"),
        ("주거", "주거"),
        ("급여", "급여"),
        ("기타", "기타"),
    ]
    TYPE_CHOICES = [("expense", "지출"), ("income", "수입")]

    user = models.ForeignKey(UserProfile, on_delete=models.CASCADE, related_name="transactions")
    date = models.DateTimeField()
    amount = models.IntegerField(help_text="음수=지출, 양수=수입")
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default="기타")
    merchant = models.CharField(max_length=100, default="")
    tx_type = models.CharField(max_length=10, choices=TYPE_CHOICES, default="expense")

    class Meta:
        ordering = ["-date"]

    def __str__(self):
        return f"{self.date.strftime('%m/%d %H:%M')} {self.merchant} {self.amount:+,}원"


class Budget(models.Model):
    """월별 예산 설정"""
    user = models.ForeignKey(UserProfile, on_delete=models.CASCADE, related_name="budgets")
    month = models.CharField(max_length=7, help_text="YYYY-MM")
    total_target = models.PositiveIntegerField(default=2000000)
    essential = models.PositiveIntegerField(default=1500000, help_text="필수지출")
    leisure = models.PositiveIntegerField(default=900000, help_text="여가/자기계발")
    saving = models.PositiveIntegerField(default=600000, help_text="저축")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [("user", "month")]

    def __str__(self):
        return f"{self.user.name} {self.month} 예산 {self.total_target:,}원"


class Quest(models.Model):
    """절약 퀘스트"""
    STATUS_CHOICES = [
        ("in_progress", "진행 중"),
        ("completed", "완료"),
        ("failed", "실패"),
    ]
    SOURCE_CHOICES = [
        ("ai", "AI 생성"),
        ("user", "직접 생성"),
    ]

    user = models.ForeignKey(UserProfile, on_delete=models.CASCADE, related_name="quests")
    title = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    target_amount = models.PositiveIntegerField(default=0, help_text="목표 한도(원)")
    current_amount = models.PositiveIntegerField(default=0, help_text="현재 사용액(원)")
    deadline = models.DateField()
    difficulty = models.PositiveSmallIntegerField(default=2, help_text="1~3 별")
    reward_points = models.PositiveIntegerField(default=100)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="in_progress")
    source = models.CharField(max_length=10, choices=SOURCE_CHOICES, default="ai")
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def progress_pct(self):
        if self.target_amount == 0:
            return 0
        return min(100, int((self.current_amount / self.target_amount) * 100))

    def __str__(self):
        return f"{self.title} [{self.get_status_display()}]"
