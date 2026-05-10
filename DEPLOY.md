# 🚂 Railway 배포 가이드

> 이 가이드를 따라 하면 **15분 안에** MoneyFit을 인터넷에 공개할 수 있어요.

---

## 📋 사전 준비물

- ✅ GitHub 계정
- ✅ Railway 계정 ([railway.com](https://railway.com))
- ✅ Anthropic API 키 (`sk-ant-...`)

---

## 🚀 1단계: GitHub에 코드 올리기

```bash
cd moneyfit

# Git 초기화 (이미 했다면 스킵)
git init
git add .
git commit -m "Initial commit: MoneyFit"

# GitHub 저장소 만들고 연결
git remote add origin https://github.com/본인계정/moneyfit.git
git branch -M main
git push -u origin main
```

⚠️ **중요:** `.env` 파일은 절대 push하지 마세요! (`.gitignore`로 자동 차단됨)

---

## 🚀 2단계: Railway에서 프로젝트 만들기

1. https://railway.com 접속 → 로그인
2. **`+ New Project`** 클릭
3. **`Deploy from GitHub repo`** 선택
4. **`moneyfit`** 저장소 선택
5. ✅ Railway가 자동으로 빌드 시작!

---

## 🔑 3단계: 환경변수 설정 (가장 중요!)

서비스 카드 클릭 → **`Variables`** 탭 → **`+ New Variable`**

다음 4개를 추가하세요:

| Variable | Value | 설명 |
|----------|-------|------|
| `ANTHROPIC_API_KEY` | `sk-ant-...` | Claude API 키 |
| `DJANGO_SECRET_KEY` | (50자 이상 랜덤) | Django 보안 키 |
| `DEBUG` | `False` | 운영 모드 |
| `PYTHON_VERSION` | `3.12` | Python 버전 |

### 🎲 SECRET_KEY 만드는 법

터미널에서:
```bash
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

→ 출력된 문자열을 `DJANGO_SECRET_KEY` 값으로 입력

---

## 🌐 4단계: 도메인 발급

서비스 카드 → **`Settings`** 탭 → **`Networking`** 섹션
→ **`Generate Domain`** 클릭

✅ `moneyfit-production-xxxx.up.railway.app` 같은 주소 발급!

---

## ✅ 5단계: 배포 확인

발급받은 도메인 접속 후 확인:

- [ ] 대시보드 정상 표시
- [ ] 우측 상단 **`AI` 뱃지** (`Mock` 아님!)
- [ ] 챗봇이 실제 Claude로 답변
- [ ] 모든 페이지가 깔끔하게 보임

---

## 🔄 코드 수정 후 재배포

GitHub에 push만 하면 **자동 재배포**됩니다:

```bash
git add .
git commit -m "Update: 변경 내용"
git push
```

---

## 💰 비용 안내

### Railway
- 신규 가입 시 **$5 크레딧** 제공
- 작은 Django 앱 기준 **월 $1~3 정도** 사용
- **GitHub Student Pack** 가입 시 → $5/월 무료 ($60/년)

### Claude API
- Sonnet 4.6: $3 / 1M tokens (메인 분석)
- Haiku 4.5: $0.25 / 1M tokens (챗봇·분류)
- 시연 1회 기준: 수십원~수백원

---

## 🆘 자주 발생하는 에러

### 🔴 `DisallowedHost`
→ `settings.py`의 `ALLOWED_HOSTS = ["*"]` 확인 (이미 설정됨)

### 🔴 정적 파일(CSS) 안 보임
→ `whitenoise` 설치 확인:
```bash
pip install whitenoise
git add requirements.txt
git commit -m "Add whitenoise"
git push
```

### 🔴 502 Bad Gateway
→ Railway 로그 확인: 서비스 카드 → `Deployments` → `View Logs`

### 🔴 `OperationalError: no such table`
→ `Procfile`에 `migrate` 명령어가 있는지 확인 (이미 설정됨)

### 🔴 빌드는 되는데 키가 인식 안 됨
→ Railway Variables 탭에서 `ANTHROPIC_API_KEY` 재확인
→ 변수 이름 띄어쓰기/오타 확인

---

## 🎯 발표 시연 팁

### ✨ 워밍업
시연 직전 한 번 사이트 접속 → 첫 요청 지연 방지

### ✨ QR 코드
발표 자료에 QR 코드 추가 → 청중도 직접 접속 가능

### ✨ 백업 플랜
- 로컬 서버도 미리 켜두기
- 미리 캡처해둔 스크린샷 PPT 준비

### ✨ 도메인 줄이기 (선택)
긴 Railway 도메인을 bit.ly로 단축
- `https://moneyfit-production-1234.up.railway.app`
- → `https://bit.ly/moneyfit-demo`

---

## 📋 최종 체크리스트

### 배포 전
- [ ] `requirements.txt` ✅ (이 zip에 포함됨)
- [ ] `Procfile` ✅ (이 zip에 포함됨)
- [ ] `runtime.txt` ✅ (이 zip에 포함됨)
- [ ] `railway.json` ✅ (이 zip에 포함됨)
- [ ] `settings.py` 운영 설정 ✅ (이 zip에 포함됨)
- [ ] `.gitignore` 설정 ✅ (이 zip에 포함됨)
- [ ] GitHub에 push

### Railway 설정
- [ ] GitHub 저장소 연결
- [ ] `ANTHROPIC_API_KEY` 환경변수
- [ ] `DJANGO_SECRET_KEY` 환경변수
- [ ] `DEBUG=False` 환경변수
- [ ] 도메인 발급
- [ ] 사이트 접속 테스트

### 시연 직전
- [ ] 사이트 한 번 접속 (워밍업)
- [ ] `AI` 뱃지 표시 확인
- [ ] 챗봇 한 번 테스트
- [ ] QR 코드 생성

---

화이팅! 🚀
