"""
코인/뉴스 다이제스트 봇
하루 3번 실행되어 주요 코인 이벤트와 뉴스를 텔레그램으로 전송합니다.
"""
import os
import json
import time
import requests
import feedparser
from datetime import datetime, timezone, timedelta
from anthropic import Anthropic

# ============ 환경변수 ============
TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"]
TELEGRAM_CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]
ANTHROPIC_API_KEY = os.environ["ANTHROPIC_API_KEY"]

KST = timezone(timedelta(hours=9))
HEADERS = {"User-Agent": "Mozilla/5.0 (NewsBot/1.0)"}

# ============ 1. 수집 함수들 ============

def fetch_rss(url, limit=15):
    """RSS 피드에서 최근 항목 가져오기"""
    try:
        feed = feedparser.parse(url, request_headers=HEADERS)
        items = []
        for entry in feed.entries[:limit]:
            items.append({
                "title": entry.get("title", ""),
                "link": entry.get("link", ""),
                "summary": entry.get("summary", "")[:300],
                "published": entry.get("published", ""),
            })
        return items
    except Exception as e:
        print(f"[RSS 실패] {url}: {e}")
        return []

def fetch_defillama_unlocks():
    """DefiLlama - 다가오는 토큰 언락"""
    try:
        r = requests.get("https://api.llama.fi/emissions", headers=HEADERS, timeout=30)
        data = r.json()
        now = datetime.now(timezone.utc).timestamp()
        upcoming = []
        for coin in data:
            events = coin.get("upcomingEvent", [])
            for ev in events:
                ts = ev.get("timestamp", 0)
                if now < ts < now + 5 * 86400:  # 5일 이내
                    upcoming.append({
                        "name": coin.get("name", ""),
                        "symbol": coin.get("tSymbol", ""),
                        "timestamp": ts,
                        "usd_value": ev.get("noOfTokens", [0])[0] * coin.get("tPrice", 0),
                        "link": f"https://defillama.com/unlocks/{coin.get('name','').lower().replace(' ','-')}",
                    })
        return sorted(upcoming, key=lambda x: x["timestamp"])[:10]
    except Exception as e:
        print(f"[언락 실패] {e}")
        return []

def fetch_coingecko_trending():
    """CoinGecko - 24시간 트렌딩 코인"""
    try:
        r = requests.get("https://api.coingecko.com/api/v3/search/trending", headers=HEADERS, timeout=30)
        data = r.json()
        trending = []
        for item in data.get("coins", [])[:10]:
            coin = item.get("item", {})
            trending.append({
                "name": coin.get("name", ""),
                "symbol": coin.get("symbol", ""),
                "rank": coin.get("market_cap_rank"),
                "link": f"https://www.coingecko.com/en/coins/{coin.get('id','')}",
            })
        return trending
    except Exception as e:
        print(f"[트렌딩 실패] {e}")
        return []

def fetch_defillama_stablecoins():
    """디페깅 감지 - 페그에서 1% 이상 이탈한 스테이블코인"""
    try:
        r = requests.get("https://stablecoins.llama.fi/stablecoins?includePrices=true", headers=HEADERS, timeout=30)
        data = r.json()
        depegged = []
        for coin in data.get("peggedAssets", [])[:50]:
            price = coin.get("price")
            if price and abs(float(price) - 1.0) > 0.01:
                depegged.append({
                    "name": coin.get("name", ""),
                    "symbol": coin.get("symbol", ""),
                    "price": float(price),
                    "link": f"https://defillama.com/stablecoin/{coin.get('name','').lower().replace(' ','-')}",
                })
        return depegged
    except Exception as e:
        print(f"[스테이블 실패] {e}")
        return []

def fetch_38_ipo():
    """38커뮤니케이션 - 국내 공모주 일정 (간단 스크래핑)"""
    try:
        from bs4 import BeautifulSoup
        r = requests.get("https://www.38.co.kr/html/fund/index.htm?o=k", headers=HEADERS, timeout=30)
        r.encoding = "euc-kr"
        soup = BeautifulSoup(r.text, "html.parser")
        rows = soup.select("table.summary_view tr")[1:8]
        ipos = []
        for row in rows:
            cols = [c.get_text(strip=True) for c in row.select("td")]
            if len(cols) >= 3:
                ipos.append({
                    "name": cols[0],
                    "date": cols[1] if len(cols) > 1 else "",
                    "link": "https://www.38.co.kr/html/fund/index.htm?o=k",
                })
        return ipos
    except Exception as e:
        print(f"[공모주 실패] {e}")
        return []

# ============ 2. 전체 수집 ============

def collect_all():
    print("📥 데이터 수집 시작...")
    data = {
        "unlocks": fetch_defillama_unlocks(),
        "trending": fetch_coingecko_trending(),
        "depegs": fetch_defillama_stablecoins(),
        "hacks": fetch_rss("https://rekt.news/rss/feed.xml", 10),
        "coindesk": fetch_rss("https://www.coindesk.com/arc/outboundfeeds/rss/", 20),
        "cointelegraph": fetch_rss("https://cointelegraph.com/rss", 20),
        "theblock": fetch_rss("https://www.theblock.co/rss.xml", 15),
        "reuters_world": fetch_rss("https://feeds.reuters.com/reuters/worldNews", 15),
        "binance_announce": fetch_rss("https://www.binance.com/en/support/announcement/c-48?navId=48", 10),
        "ipos": fetch_38_ipo(),
    }
    for k, v in data.items():
        print(f"  {k}: {len(v)}건")
    return data

# ============ 3. Claude로 다이제스트 생성 ============

def build_digest(data):
    print("🤖 Claude로 요약 생성 중...")
    client = Anthropic(api_key=ANTHROPIC_API_KEY)

    prompt = f"""당신은 코인 트레이더를 위한 뉴스 큐레이터입니다.
아래 원시 데이터를 보고 **텔레그램 다이제스트**를 작성해주세요.

【원시 데이터】
{json.dumps(data, ensure_ascii=False, indent=2)[:30000]}

【작성 규칙】
1. 한국어로 작성, 텔레그램 HTML 형식 사용 (<b>굵게</b>, <a href="URL">링크</a>)
2. 아래 섹션 순서대로, 해당 섹션에 내용이 없으면 섹션 자체를 생략
3. 각 항목은 한 줄로 간결하게, 끝에 반드시 (<a href="원본링크">링크</a>) 첨부
4. 중복되거나 시시한 뉴스는 과감히 제외. "정말 중요한 것"만 선별
5. 코인명은 $TICKER 형식으로 표기
6. 전체 길이는 3500자 이내

【섹션 구조】
📊 <b>코인 브리핑</b> - {datetime.now(KST).strftime('%m/%d %H시')}

🔓 <b>다가오는 토큰 언락</b> (5일 이내, 영향 큰 것만)
🚀 <b>TGE/신규 상장</b> (거래소 공지에서 추출)
🪂 <b>주목할 에어드랍/이벤트</b>
🚨 <b>사건·사고</b> (해킹, 디페깅, 대형 청산 등)
🔥 <b>트위터 화제 코인</b> (CoinGecko 트렌딩)
🌍 <b>거시/매크로</b> (CPI, FOMC, 전쟁, 규제 등 — 코인에 영향 있는 것만)
🇰🇷 <b>국내 공모주</b>

출력은 다이제스트 본문만. 서두/마무리 멘트 금지."""

    resp = client.messages.create(
        model="claude-sonnet-4-5",
        max_tokens=4000,
        messages=[{"role": "user", "content": prompt}],
    )
    return resp.content[0].text

# ============ 4. 텔레그램 전송 ============

def send_telegram(text):
    print("📤 텔레그램 전송 중...")
    # 텔레그램은 메시지당 4096자 제한 → 분할
    chunks = []
    while text:
        if len(text) <= 4000:
            chunks.append(text)
            break
        split_at = text.rfind("\n", 0, 4000)
        if split_at == -1:
            split_at = 4000
        chunks.append(text[:split_at])
        text = text[split_at:].lstrip()

    for chunk in chunks:
        r = requests.post(
            f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage",
            json={
                "chat_id": TELEGRAM_CHAT_ID,
                "text": chunk,
                "parse_mode": "HTML",
                "disable_web_page_preview": True,
            },
            timeout=30,
        )
        if not r.ok:
            print(f"전송 실패: {r.text}")
        time.sleep(1)

# ============ 5. 메인 ============

def main():
    try:
        data = collect_all()
        digest = build_digest(data)
        print("\n--- 생성된 다이제스트 ---\n")
        print(digest)
        print("\n------------------------\n")
        send_telegram(digest)
        print("✅ 완료")
    except Exception as e:
        # 실패해도 알림은 보내기
        err_msg = f"⚠️ 뉴스봇 실행 실패\n<code>{str(e)[:500]}</code>"
        try:
            send_telegram(err_msg)
        except:
            pass
        raise

if __name__ == "__main__":
    main()
