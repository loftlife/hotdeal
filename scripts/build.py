#!/usr/bin/env python3
"""핫딜척척 정적 사이트 빌드: data/ -> site/

모든 가격은 배송비 포함가(total = price + ship)로 계산해요.
배송비를 모르는 상품(ship=None)은 순위와 그래프에서 빼요.
"""
import json, html, datetime, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA, SITE = ROOT / "data", ROOT / "site"
DOMAIN = "https://hotdeal.chuckchuck.kr"
ADSENSE = "ca-pub-9525174569093022"
KST = datetime.timezone(datetime.timedelta(hours=9))
CATS = ["가전·디지털", "식품", "생활용품", "육아", "패션·뷰티", "반려동물", "여행·레저"]
ICONS = {
    "가전·디지털": '<path d="M4 6h16v10H4zM9 20h6M12 16v4"/>',
    "식품": '<path d="M7 3v8a3 3 0 0 0 6 0V3M10 3v18M17 3c-2 2-2 7 0 9v9"/>',
    "생활용품": '<path d="M9 3h6v4l2 3v11H7V10l2-3z"/>',
    "육아": '<circle cx="12" cy="9" r="5"/><path d="M5 21c1-4 4-6 7-6s6 2 7 6"/>',
    "패션·뷰티": '<path d="M9 3h6l4 4-3 3v11H8V10L5 7z"/>',
    "여행·레저": '<path d="M4 20h16M6 20V10l6-6 6 6v10M10 20v-5h4v5"/>',
    "반려동물": '<circle cx="7" cy="9" r="2"/><circle cx="17" cy="9" r="2"/><circle cx="10" cy="5" r="2"/><circle cx="14" cy="5" r="2"/><path d="M8 17c0-3 2-5 4-5s4 2 4 5-2 3-4 3-4 0-4-3"/>',
}
DISCLOSURE = "이 사이트는 쿠팡 파트너스 등 제휴 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다."
e = lambda s: html.escape(str(s), quote=True)
won = lambda v: f"{round(v):,}"


def load(name, default):
    p = DATA / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def history(deal_id):
    return load(f"history/{deal_id}.json", [])


def stats(deal):
    """최근 90일 배송비 포함가 기준 평균·최저와 배지."""
    h = [x["total"] for x in history(deal["id"])[-90:] if x.get("total")]
    total = deal["total"]
    if len(h) < 7:  # 기록이 1주일 안 되면 판단하지 않아요
        return {"avg": None, "min": None, "drop": 0, "badge": None, "days": len(h)}
    avg, low = sum(h) / len(h), min(h)
    drop = 1 - total / avg
    if total <= low:
        badge = ("low", f"최근 {min(len(h), 90)}일 최저가")
    elif drop > 0.04:
        badge = ("below", f"평균보다 {round(drop * 100)}% 저렴")
    else:
        badge = ("usual", "평소 가격")
    return {"avg": avg, "min": low, "drop": drop, "badge": badge, "days": len(h)}


def pic(deal):
    if deal.get("image"):
        return f'<div class="pic"><img src="{e(deal["image"])}" alt="" loading="lazy" referrerpolicy="no-referrer"></div>'
    icon = ICONS.get(deal.get("cat"), ICONS["생활용품"])
    return f'<div class="pic"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{icon}</svg></div>'


def split(d):
    ship = "0원" if d["ship"] == 0 else f'{won(d["ship"])}원'
    return f'<span>상품가 <b>{won(d["price"])}원</b></span> <span>+ 배송비 <b>{ship}</b></span>'


def badge(s):
    return f'<span class="badge {s["badge"][0]}">{e(s["badge"][1])}</span>' if s["badge"] else ""


def page(title, desc, path, body, extra_head=""):
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light only">
<link rel="icon" type="image/png" sizes="32x32" href="/assets/favicon-32.png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="manifest" href="/manifest.webmanifest">
<meta name="apple-mobile-web-app-title" content="핫딜척척">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{DOMAIN}/{path}">
<link rel="canonical" href="{DOMAIN}/{path}">
<meta name="naver-site-verification" content="b558cbfdbd4268b6ba753acf6e7c9d8cd1655654" />
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/pretendard@1.3.9/dist/web/static/pretendard.css">
<link rel="stylesheet" href="assets/style.css?v={VERSION}">
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={ADSENSE}" crossorigin="anonymous"></script>
{extra_head}</head>
<body>
<header><div class="wrap">
  <a class="logo" href="index.html"><i>%</i>핫딜척척</a>
  <nav><a href="picks.html">추천 특가</a><a href="hot.html">지금 올라온 핫딜</a></nav>
</div></header>
<div class="disc"><div class="wrap">{DISCLOSURE}</div></div>
<main>{body}</main>
<footer><div class="wrap">
  <div class="links"><a href="about.html">소개</a><a href="privacy.html">개인정보처리방침</a><a href="contact.html">문의</a><a href="https://money.chuckchuck.kr">머니척척</a></div>
  <p>{DISCLOSURE}</p>
  <p>표시 가격은 배송비 포함가이며 조회 시점 기준이에요. 구매 전 쇼핑몰에서 최종 가격을 확인해 주세요.</p>
  <p>© 2026 핫딜척척 · 로프트라이프</p>
</div></footer>
</body>
</html>
"""


def deal_card(d, s, i):
    return (f'<button class="deal" data-i="{i}" data-cat="{e(d["cat"])}" data-total="{d["total"]}" data-drop="{s["drop"]:.4f}">'
            f'<div class="meta">{e(d["shop"])} · {e(d.get("deliv", ""))}</div><h3>{e(d["name"])}</h3>'
            f'<div>{badge(s)}</div><div class="body">{pic(d)}<div>'
            f'<div class="total">{won(d["total"])}<small>원</small></div><div class="split">{split(d)}</div></div></div></button>')


def hot_row(c):
    if c.get("total") is not None:
        price = "무료" if c["total"] == 0 else f'{won(c["total"])}<small>원</small>'
        sub = "" if c["total"] == 0 else ("무료배송" if c["ship"] == 0 else f'상품가 {won(c["price"])}원 + 배송비 {won(c["ship"])}원')
    elif c.get("price") is not None:
        price, sub = f'{won(c["price"])}<small>원</small>', "배송비 확인 필요"
    elif c.get("foreign"):
        price, sub = e(c["foreign"]), "해외 가격 · 관부가세 별도"
    else:
        price, sub = "", ""
    pr = f'<div class="hp"><b>{price}</b><span>{sub}</span></div>' if price else ""
    shop = f'<span class="shop">{e(c["shop"])}</span>' if c.get("shop") else ""
    return (f'<li data-r="{e(c["region"])}" data-s="{e(c["source"])}"><a href="{e(c["url"])}" rel="nofollow noopener" target="_blank">'
            f'<div class="hm">{shop}<span>{e(c["source"])} {e(c["board"])}</span> · <time datetime="{e(c["time"])}"></time></div>'
            f'<div class="ht">{e(c["name"])}</div>{pr}</a></li>')


DIALOG = """  <dialog id="dlg"><div class="dlg">
    <button class="x" id="dx" aria-label="닫기">×</button>
    <div class="meta" id="dmeta"></div>
    <h3 id="dname" style="font-size:24px;font-weight:800;padding-right:48px;letter-spacing:-.01em"></h3>
    <div id="dbadge"></div>
    <div class="plabel">배송비 포함가</div>
    <div class="total" id="dtotal"></div>
    <div class="split" id="dsplit"></div>
    <div id="dgraph">
      <div class="seg" id="dper" style="margin-top:16px"><button data-d="30">1개월</button><button class="on" data-d="90">3개월</button><button data-d="180">전체</button></div>
      <div class="chartbox"><div class="ct"><span>가격 변동 (배송비 포함)</span><span id="drange"></span></div><svg class="chart" id="dchart"></svg></div>
      <div class="stats" id="dstats"></div>
    </div>
    <p class="note" id="dwait" hidden>가격 기록을 모으는 중이에요. 1주일쯤 지나면 그래프가 보여요.</p>
    <div id="dshopsbox" hidden><div class="plabel">쇼핑몰별 배송비 포함가</div><ul class="shops" id="dshops"></ul></div>
    <a class="btn" id="dgo" href="#" rel="sponsored noopener" target="_blank">쇼핑몰에서 보기</a>
    <div class="aff">제휴 링크 · 가격과 배송비는 조회 시점 기준이에요</div>
  </div></dialog>"""


def prep_picks(deals):
    rows = []
    for d in deals:
        if d.get("ship") is None:  # 배송비 모르면 특가 목록에서 빼요
            continue
        d["total"] = d["price"] + d["ship"]
        st = stats(d)
        if st["days"] < 7 and d.get("orig"):  # 기록이 쌓이기 전에는 쇼핑몰 정가 대비 할인율로 순서를 정해요
            st["drop"] = max(0, 1 - d["total"] / d["orig"])
        rows.append((d, st))
    rows.sort(key=lambda r: -r[1]["drop"])  # 메인 롤링 5개도 이 순서(할인 폭 큰 순)
    client = []
    for d, s in rows:
        h = [x for x in history(d["id"])[-180:] if x.get("total")]
        client.append({"name": d["name"], "cat": d["cat"], "shop": d["shop"], "deliv": d.get("deliv", ""),
                       "price": d["price"], "ship": d["ship"], "total": d["total"], "url": d["url"],
                       "badge": s["badge"], "h": [[x["date"], x["total"]] for x in h],
                       "offers": d.get("offers", []), "chk": d.get("checked", "")})
    return rows, client


def tail(client):
    return (DIALOG + f"""
  <script type="application/json" id="data">{json.dumps(client, ensure_ascii=False).replace("</", "<\\/")}</script>
  <script src="assets/app.js?v={VERSION}"></script>
""")


EMPTY_PICKS = '<div class="empty" style="grid-column:1/-1"><b>오늘의 특가를 준비하고 있어요</b>곧 배송비 포함가로 정리한 특가가 올라와요.</div>'
EMPTY_HOT = '<li class="empty"><b>핫딜을 모으고 있어요</b>잠시 뒤 다시 들러 주세요.</li>'
HOT_NOTE = '<p class="note">커뮤니티가 공식으로 제공하는 RSS에서 제목과 링크만 가져와요. 누르면 원래 글로 이동해요. 가격은 글 제목 기준이라 지금은 품절이거나 바뀌었을 수 있어요.</p>'
CP_BANNER = """    <div class="cp">
      <div class="cp-t">쿠팡 카테고리 베스트</div>
      <iframe src="https://ads-partners.coupang.com/widgets.html?id=1068628&template=carousel&trackingCode=AF5290367&subId=hotdeal&width=680&height=140&tsource=" width="680" height="140" frameborder="0" scrolling="no" referrerpolicy="unsafe-url" loading="lazy" title="쿠팡 카테고리 베스트"></iframe>
      <div class="cp-n">이 배너는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.</div>
    </div>
"""


def slide(d, s, i):
    return (f'<div class="card slide"><p class="kick">{"지금 가장 많이 떨어진 특가" if s["days"] >= 14 else "오늘의 특가"}</p><div class="feat">{pic(d)}<div>'
            f'<div class="meta">{e(d["shop"])} · {e(d.get("deliv", ""))}</div><h3>{e(d["name"])}</h3>{badge(s)}</div></div>'
            f'<div class="plabel">배송비 포함가</div><div class="total">{won(d["total"])}<small>원</small></div><div class="split">{split(d)}</div>'
            + (f'<div class="chartbox"><div class="ct"><span>가격 변동 (3개월, 배송비 포함)</span><span>평균 {won(s["avg"])}원</span></div><svg class="chart fchart" data-i="{i}"></svg></div>' if s["days"] >= 14 else "")
            + f'<button class="btn" data-open="{i}">자세히 보기</button></div>')


def comm_items(comm):
    return comm.get("items", []) if isinstance(comm, dict) else comm


def build_index(deals, comm, updated):
    rows, client = prep_picks(deals)
    if rows:
        top = rows[:5]
        dots = "".join(f'<button aria-label="{k + 1}번째 특가"{" class=on" if k == 0 else ""}></button>' for k in range(len(top)))
        feat = (f'<div class="roll" id="roll"><div class="track" id="track">{"".join(slide(d, s, i) for i, (d, s) in enumerate(top))}</div>'
                + (f'<div class="dots" id="dots">{dots}</div>' if len(top) > 1 else "") + '</div>')
    else:
        feat = '<div class="card"><p class="kick">핫딜척척은 이렇게 보여드려요</p><h3>모든 가격은 배송비 포함가</h3><p class="muted" style="margin-top:8px">크게 보이는 가격은 항상 배송비까지 더한 금액이에요.</p></div>'
    cards = "".join(deal_card(d, s, i) for i, (d, s) in enumerate(rows[:12])) or EMPTY_PICKS
    citems = comm_items(comm)
    hot = "".join(hot_row(c) for c in citems[:24])
    # 커뮤니티 핫딜을 못 가져온 때는 빈 칸 대신 쿠팡 배너·광고만 보여 줘요
    hotsec = (f"""  <section class="band" id="hot"><div class="wrap">
    <div class="head"><div><h2>지금 올라온 핫딜</h2><div class="muted">뽐뿌·루리웹 · 30분마다 갱신</div></div><a class="morel" href="hot.html">더보기 →</a></div>
    <ul class="hl" id="hlist">{hot}</ul>
    <a class="more" href="hot.html">지금 올라온 핫딜 {len(citems)}개 전체 보기</a>
    {HOT_NOTE}
{CP_BANNER}    <div class="ad">광고</div>
  </div></section>
""" if hot else
              f"""  <section class="band" id="hot"><div class="wrap">\n{CP_BANNER}    <div class="ad">광고</div>\n  </div></section>\n""")
    body = f"""
  <section class="hero"><div class="wrap">
    <div>
      <h1>오늘의 핫딜,<br>배송비까지 더해서.</h1>
      <p>핫딜척척이 고른 특가와 커뮤니티 핫딜을 한곳에서 봐요. 크게 보이는 가격은 항상 배송비 포함가예요.</p>
      <form class="search" action="hot.html"><input name="q" placeholder="핫딜 검색 (예: 라면, 에어팟)" aria-label="핫딜 검색"><button>검색</button></form>
    </div>
    {feat}
  </div></section>
  <section class="band" id="today"><div class="wrap">
    <div class="head"><div><h2>핫딜척척 추천 특가</h2><div class="muted">배송비 포함가 기준 · 마지막 갱신 {e(updated)}</div></div><a class="morel" href="picks.html">더보기 →</a></div>
    <div class="grid" id="deals">{cards}</div>
    <a class="more" href="picks.html">추천 특가 {len(rows)}개 전체 보기</a>
  </div></section>
{hotsec}""" + tail(client)
    return page("핫딜척척 - 배송비 포함가로 보는 오늘의 특가와 커뮤니티 핫딜",
                "핫딜척척이 고른 오늘의 특가와 뽐뿌·루리웹 커뮤니티 핫딜을 배송비 포함가로 한곳에서 보세요.", "", body)


def build_picks(deals, updated):
    rows, client = prep_picks(deals)
    cards = "".join(deal_card(d, s, i) for i, (d, s) in enumerate(rows)) or EMPTY_PICKS
    seg = '<button data-c="전체" class="on">전체</button>' + "".join(f'<button data-c="{c}">{c}</button>' for c in CATS)
    body = f"""
  <section class="band sub" id="today"><div class="wrap">
    <div class="head">
      <div><h1 class="h2">핫딜척척 추천 특가</h1><div class="muted" id="cnt">{len(rows)}개 상품 · 배송비 포함가 기준</div></div>
      <div class="sort" id="sort"><button class="on" data-s="drop">많이 떨어진 순</button><button data-s="low">낮은 가격 순</button></div>
    </div>
    <div class="seg" id="cats">{seg}</div>
    <div class="grid" id="deals">{cards}</div>
    <p class="note">순위와 할인 폭은 모두 배송비 포함가로 계산해요. 배송비를 알 수 없는 상품은 빼요. 가격과 배송비는 조회 시점 기준이며 쇼핑몰에서 바뀔 수 있어요. 마지막 갱신: {e(updated)}</p>
{CP_BANNER}    <div class="ad">광고</div>
  </div></section>
""" + tail(client)
    return page("핫딜척척 추천 특가 - 배송비 포함가 기준", "핫딜척척이 고른 오늘의 특가를 배송비 포함가와 가격 그래프로 비교하세요.", "picks.html", body)


def build_hot(comm):
    citems = comm_items(comm)
    hot = "".join(hot_row(c) for c in citems) or EMPTY_HOT
    srcs = '<button data-f="전체" class="on">전체</button><button data-f="국내">국내</button><button data-f="해외">해외</button>' + "".join(
        f'<button data-f="{e(x)}">{e(x)}</button>' for x in dict.fromkeys(c["source"] for c in citems))
    body = f"""
  <section class="band sub" id="hot"><div class="wrap">
    <div class="head"><div><h1 class="h2">지금 올라온 핫딜</h1><div class="muted" id="hcnt">{len(citems)}개 · 최근 3일</div></div></div>
    <form class="search line" id="hform"><input id="hq" name="q" placeholder="핫딜 검색" aria-label="핫딜 검색"><button>검색</button></form>
    <div class="seg" id="hsrc">{srcs}</div>
    <ul class="hb" id="hlist">{hot}</ul>
    <button class="more" id="hmore" hidden>더 보기</button>
    {HOT_NOTE}
    <div class="ad">광고</div>
  </div></section>
""" + tail([])
    return page("지금 올라온 핫딜 - 핫딜척척", "뽐뿌·루리웹 커뮤니티 핫딜을 30분마다 모아 배송비 포함가로 보여드려요.", "hot.html", body)


def prose(title, inner, path):
    return page(f"{title} - 핫딜척척", f"핫딜척척 {title}", path, f'<div class="wrap prose">{inner}</div>')


ABOUT = """<h1>핫딜척척 소개</h1>
<p>핫딜척척은 여러 쇼핑몰의 특가를 <b>배송비 포함가</b>로 모아 보여주는 사이트예요. 상품가만 싸고 배송비가 비싼 경우를 걸러 내기 위해, 크게 보이는 가격은 항상 배송비까지 더한 금액이에요.</p>
<p>상품마다 가격을 하루 3번 기록해서, 지금 가격이 평소보다 싼지 그래프로 보여드려요.</p>
<h2>가격 정보는 어디서 오나요</h2>
<p>쇼핑몰 화면을 긁어오지 않고, 쿠팡 파트너스 등 각 쇼핑몰의 공식 API와 제휴 프로그램으로 받은 정보만 사용해요. 가격과 배송비는 조회 시점 기준이며, 쇼핑몰에서 바뀔 수 있어요.</p>
<h2>제휴 수수료 안내</h2>
<p>""" + DISCLOSURE + """ 수수료는 사이트 운영에 쓰이며, 구매자가 내는 가격에는 영향을 주지 않아요.</p>
<p>핫딜척척은 <a href="https://money.chuckchuck.kr">머니척척</a>과 같은 척척 시리즈 사이트예요.</p>"""

PRIVACY = """<h1>개인정보처리방침</h1>
<p>핫딜척척(이하 "사이트")은 이용자의 개인정보를 중요하게 생각합니다.</p>
<h2>1. 수집하는 정보</h2>
<p>사이트는 회원가입이 없으며, 이름·연락처 등 개인정보를 수집하지 않습니다. 검색어와 필터 선택은 이용자의 기기 안에서만 처리됩니다.</p>
<h2>2. 쿠키와 광고</h2>
<p>사이트는 Google AdSense 등 제3자 광고를 게재할 수 있습니다. Google을 포함한 제3자 공급업체는 쿠키를 사용하여 이용자의 이전 방문 기록을 바탕으로 광고를 게재할 수 있습니다. 이용자는 Google 광고 설정에서 맞춤 광고를 해제할 수 있습니다.</p>
<h2>3. 제휴 링크</h2>
<p>상품 링크는 쿠팡 파트너스 등 제휴 링크이며, 링크를 통해 쇼핑몰로 이동하면 해당 쇼핑몰이 구매 확인을 위해 쿠키를 사용할 수 있습니다. 쇼핑몰의 개인정보 처리는 각 쇼핑몰의 방침을 따릅니다.</p>
<h2>4. 방문 통계</h2>
<p>사이트 개선을 위해 방문 수, 접속 기기 같은 익명 통계를 수집할 수 있으며, 이 정보로 개인을 식별하지 않습니다.</p>
<h2>5. 문의</h2>
<p>개인정보 관련 문의: loftlife@naver.com</p>
<p>시행일: 2026년 12월 17일</p>"""

CONTACT = """<h1>문의</h1>
<p>가격 오류 제보, 광고·제휴 문의, 커뮤니티 글 삭제 요청은 아래 메일로 보내 주세요.</p>
<ul><li>이메일: loftlife@naver.com</li><li>상호: 로프트라이프</li><li>대표: 오승현</li></ul>
<p>커뮤니티 핫딜 목록에 실린 글의 작성자나 운영자가 삭제를 요청하면 바로 내려요.</p>"""


def main():
    global VERSION
    now = datetime.datetime.now(KST)
    VERSION = now.strftime("%y%m%d%H%M")
    meta = load("deals.json", {"updated": "", "deals": []})
    upd = meta.get("updated") or now.strftime("%m월 %d일 %H:%M")
    out = {
        "index.html": build_index(meta["deals"], load("community.json", {}), upd),
        "picks.html": build_picks(meta["deals"], upd),
        "hot.html": build_hot(load("community.json", {})),
        "about.html": prose("소개", ABOUT, "about.html"),
        "privacy.html": prose("개인정보처리방침", PRIVACY, "privacy.html"),
        "contact.html": prose("문의", CONTACT, "contact.html"),
    }
    for name, text in out.items():
        (SITE / name).write_text(text, encoding="utf-8")
    (SITE / "CNAME").write_text("hotdeal.chuckchuck.kr\n")
    (SITE / ".nojekyll").write_text("")
    (SITE / "ads.txt").write_text("google.com, pub-9525174569093022, DIRECT, f08c47fec0942fa0\n")
    (SITE / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {DOMAIN}/sitemap.xml\n")
    today = now.strftime("%Y-%m-%d")
    urls = "".join(f"<url><loc>{DOMAIN}/{p}</loc><lastmod>{today}</lastmod></url>" for p in ["", "picks.html", "hot.html", "about.html", "privacy.html", "contact.html"])
    (SITE / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n')
    print(f"built {len(out)} pages, {len(meta['deals'])} deals")


VERSION = "0"
if __name__ == "__main__":
    main()
