# 🤖 코인 뉴스 다이제스트 봇

하루 3번(오전 8시·오후 1시·오후 8시 KST) 주요 코인 이벤트와 뉴스를 텔레그램으로 받아보는 개인용 봇입니다.

## 📦 수집 소스

- **토큰 언락**: DefiLlama Emissions API
- **트렌딩 코인**: CoinGecko Trending API
- **디페깅 감지**: DefiLlama Stablecoins API
- **해킹/사건**: RektNews RSS
- **코인 뉴스**: CoinDesk, CoinTelegraph, The Block RSS
- **거래소 공지**: Binance 공지 RSS
- **거시 뉴스**: Reuters World RSS
- **국내 공모주**: 38커뮤니케이션

수집된 원시 데이터를 Claude가 한국어 다이제스트로 정리해서 전송합니다.

## 🚀 셋업 (최초 1회)

### 1. 텔레그램 봇 만들기
1. 텔레그램에서 `@BotFather` 검색 → `/newbot` → 봇 이름 정하기
2. 받은 **토큰**을 메모 (예: `7891234567:AAH...`)
3. 만든 봇과 대화 시작 후 아무 메시지나 보내기
4. `@userinfobot`에 메시지 보내서 본인 **chat_id** 확인

### 2. Anthropic API 키 발급
1. https://console.anthropic.com 가입
2. 결제 수단 등록 후 최소 $5 충전 (실제 월 사용량: 약 $1~2)
3. API Keys 메뉴에서 키 생성 → 메모

### 3. GitHub 저장소 셋업
1. 이 폴더 전체를 본인 GitHub 저장소에 업로드 (**Private** 추천)
2. 저장소 → Settings → Secrets and variables → Actions → New repository secret
3. 아래 3개 secret 등록:
   - `TELEGRAM_TOKEN` - 1번에서 받은 봇 토큰
   - `TELEGRAM_CHAT_ID` - 1번에서 확인한 chat_id
   - `ANTHROPIC_API_KEY` - 2번에서 받은 API 키

### 4. 테스트 실행
- 저장소 → Actions 탭 → "News Bot" 워크플로우 선택
- "Run workflow" 버튼으로 수동 실행
- 몇 분 뒤 텔레그램에 다이제스트가 오면 성공 ✅

## 🔧 커스터마이징

### 실행 시간 바꾸기
`.github/workflows/news-bot.yml`의 cron 값 수정. **UTC 기준**이라 한국시간 -9시간.
- KST 08:00 = UTC 23:00 (전날)
- KST 13:00 = UTC 04:00
- KST 20:00 = UTC 11:00

### 소스 추가/제거
`main.py`의 `collect_all()` 함수에서 원하는 소스를 추가하거나 주석 처리.

### 다이제스트 스타일 바꾸기
`main.py`의 `build_digest()` 함수 안 프롬프트(`prompt` 변수) 수정.
"더 짧게", "영어 용어 그대로", "이모지 줄이기" 등 자유롭게 지시 가능.

## 💰 비용

- GitHub Actions: **무료** (월 2000분 무료, 이 봇은 월 ~30분 사용)
- Claude API: **월 $1~2** (하루 3회 × 30일 × 약 $0.02)
- 기타 API: **전부 무료**

## ⚠️ 트러블슈팅

**봇이 메시지를 안 보내요**
- 텔레그램에서 봇과 대화를 먼저 시작했는지 확인
- chat_id가 음수면 그룹 채팅 id인지 확인

**Actions가 실패해요**
- Actions 탭에서 실패한 run 클릭 → 로그 확인
- Secrets 3개가 모두 등록됐는지 확인

**38커뮤니케이션 스크래핑이 자꾸 실패해요**
- 사이트 구조가 바뀌면 생길 수 있음. `fetch_38_ipo()` 함수 수정 필요
