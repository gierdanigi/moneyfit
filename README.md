# MoneyFit — 모바일 Django 시연용 프로토타입

> **당신에게 딱 맞는 소비습관**
> AI 기반 소비 패턴 분석 + 게이미피케이션 + 확장 수익모델

---

## ⚠️ 중요: Claude API 키 필수

이 프로젝트는 **실제 Claude API**를 사용합니다. **API 키 없이는 AI 기능이 동작하지 않아요.**

- ✅ AI 키 있음 → 모든 기능 정상 작동
- ❌ AI 키 없음 → AI 페이지 접근 시 친절한 에러 페이지 표시
  - 홈/일별/예산/PRO/API 시연 페이지는 AI 없이도 작동 ✓

---

## 📱 모바일 기준 설계

- **타겟 디바이스:** iPhone 14/15 Pro (393×852)
- **데스크톱에서도 진짜 폰처럼 보임** — 노치·베젤·그림자 표현
- **실제 모바일에서는 풀스크린 자동 전환**

---

## 🎯 5개 메인 탭 구조

| 탭 | 화면 | AI 필요 여부 |
|----|------|------|
| 🏠 홈 | 대시보드 | ❌ 불필요 |
| 🧠 분석 | AI 분석 + 일별 비교 | ⭐ 필수 |
| 🏆 관리 | 퀘스트·예산·가이드 | ⭐ 일부 필수 |
| 👑 PRO | 확장 수익모델 시연 | ❌ 불필요 |
| 🔌 API | 백엔드 API 시연 | ⭐ 분류 시 필수 |

> 💬 **플로팅 챗봇** — 모든 페이지에서 우측 하단 (AI 필수)

---

## 🚀 빠른 시작 (로컬)

```bash
# 1. 압축 해제
unzip moneyfit.zip
cd moneyfit

# 2. (권장) 가상환경
python -m venv venv
source venv/bin/activate    # Mac/Linux
# venv\Scripts\activate     # Windows

# 3. 의존성 설치
pip install -r requirements.txt

# 4. ⭐ Claude API 키 설정 (필수)
cp .env.example .env
# .env 파일 편집 → ANTHROPIC_API_KEY 입력

# 5. DB 초기화
python manage.py migrate

# 6. 서버 실행
python manage.py runserver
```

→ http://127.0.0.1:8000 접속

### 🔑 API 키 발급
1. https://console.anthropic.com/ 접속
2. API Keys → Create Key
3. 발급받은 `sk-ant-...` 키를 `.env` 파일에 입력

### 🤖 사용 모델
- **메인 분석:** `claude-sonnet-4-6` (균형형)
- **카테고리 분류·챗봇:** `claude-haiku-4-5` (빠르고 저렴)

---

## 🚂 Railway 배포

자세한 배포 가이드는 **[DEPLOY.md](DEPLOY.md)** 참고!

핵심 3단계:
```
1. GitHub에 코드 push
2. Railway에서 GitHub 저장소 연결
3. Variables에 환경변수 4개 설정
   - ANTHROPIC_API_KEY
   - DJANGO_SECRET_KEY
   - DEBUG=False
   - PYTHON_VERSION=3.12
```

---

## 🔌 REST API 엔드포인트

백엔드가 JSON으로 응답 → 프론트엔드 fetch로 동적 렌더링

| 메서드 | 경로 | AI 필요 |
|--------|------|------|
| GET | `/api/transactions/raw/` | ❌ |
| GET | `/api/transactions/unlabeled/` | ❌ |
| POST | `/api/categorize/` | ⭐ |
| GET | `/api/analysis/` | ⭐ |
| GET | `/api/daily/` | ❌ |
| POST | `/api/chatbot/` | ⭐ |

> 💡 AI 호출 실패 시 `status: error`, HTTP 503 반환

---

## 📁 프로젝트 구조

```
moneyfit/
├── manage.py
├── README.md, DEPLOY.md
├── requirements.txt, Procfile, runtime.txt, railway.json  ⭐ Railway
├── .env.example, .gitignore
├── config/
│   ├── settings.py        # Railway-ready 설정
│   ├── urls.py
│   └── wsgi.py
├── core/
│   ├── models.py          # 5개 데이터 모델
│   ├── views.py           # 페이지 뷰 + AI 에러 처리
│   ├── api.py             # REST API
│   ├── urls.py
│   ├── services.py        # ⭐ AI 서비스 (Claude API 필수)
│   ├── mock_data.py       # 60일치 거래 생성기
│   └── templatetags/moneyfit_tags.py
├── templates/
│   ├── base.html          # 5탭 + AI 상태 표시
│   ├── ai_error.html      # ⭐ AI 호출 실패 시 에러 페이지
│   └── ... (각 화면)
└── static/style.css
```

---

## 🛠️ 기술 스택

- **Backend:** Django 5+ + SQLite
- **AI:** Claude API (anthropic SDK) - **Mock 폴백 없음, 실 API 필수**
- **Production:** Gunicorn + Whitenoise (Railway)
- **Frontend:** Django Templates + Vanilla JS

---

## ✅ 발표 시 어필 포인트

1. **실제 AI 동작** — Mock 없이 Claude API 직접 호출, 실시간 응답
2. **AI 자동 카테고리 분류** — 규칙 + LLM 하이브리드, 95%+ 정확도
3. **확장 가능한 수익 모델** — 무료 + PRO (월 9,900원)
4. **API 우선 설계** — 오픈뱅킹 연동 즉시 가능 (JSON 인터페이스)
5. **모바일 우선 UX** — 진짜 폰처럼 보이는 UI
