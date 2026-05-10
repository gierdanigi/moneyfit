from django.urls import path
from . import views, api

urlpatterns = [
    # === 페이지 ===
    path("", views.dashboard, name="dashboard"),
    path("analysis/", views.analysis, name="analysis"),
    path("daily/", views.daily, name="daily"),
    path("budget/", views.budget_view, name="budget"),
    path("guide/", views.guide, name="guide"),
    path("quests/", views.quests, name="quests"),
    path("pro/", views.pro, name="pro"),
    path("api-demo/", views.api_demo, name="api_demo"),

    # === 퀘스트 액션 ===
    path("quests/generate/", views.quest_generate, name="quest_generate"),
    path("quests/create/", views.quest_create, name="quest_create"),
    path("quests/<int:quest_id>/complete/", views.quest_complete, name="quest_complete"),
    path("quests/<int:quest_id>/delete/", views.quest_delete, name="quest_delete"),

    # === 챗봇 ===
    path("chat/", views.chatbot_view, name="chatbot"),
    path("chat/clear/", views.chatbot_clear, name="chatbot_clear"),

    # === 시연 편의 ===
    path("reset/", views.reset_demo, name="reset_demo"),

    # === REST API (JSON) ===
    path("api/transactions/raw/", api.api_transactions_raw, name="api_transactions_raw"),
    path("api/transactions/unlabeled/", api.api_transactions_unlabeled, name="api_transactions_unlabeled"),
    path("api/categorize/", api.api_categorize, name="api_categorize"),
    path("api/analysis/", api.api_analysis, name="api_analysis"),
    path("api/daily/", api.api_daily, name="api_daily"),
    path("api/chatbot/", api.api_chatbot, name="api_chatbot"),
]
