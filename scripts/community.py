#!/usr/bin/env python3
"""커뮤니티 핫딜 모으기: 커뮤니티가 공식으로 여는 RSS만 읽어요 (화면 긁어오기 X).

- 제목·원문 링크·시간만 저장하고, 누르면 원래 글로 이동해요.
- 제목에서 쇼핑몰·가격·배송비를 읽어 배송비 포함가를 계산해요. 배송비를 모르면 비워 둬요.
- 30분마다 실행돼요. 저장소에 기록하지 않고 data/community.json과 site/community.json을 새로 만들어요.
- 어떤 곳이 잠깐 실패하면 지금 사이트에 떠 있는 목록(site/community.json)으로 그곳을 채워요.
"""
import json, re, sys, pathlib, datetime, urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "community.json"
KST = datetime.timezone(datetime.timedelta(hours=9))

# 공식 RSS가 열려 있는 곳만 (2026-12-18 확인). 딜바다는 RSS 금지, 펨코·퀘이사존·클리앙은 RSS 없음.
FEEDS = [
    {"source": "뽐뿌", "board": "뽐뿌게시판", "region": "국내", "url": "https://www.ppomppu.co.kr/rss.php?id=ppomppu"},
    {"source": "뽐뿌", "board": "해외뽐뿌", "region": "해외", "url": "https://www.ppomppu.co.kr/rss.php?id=ppomppu4"},
    {"source": "루리웹", "board": "유저 핫딜", "region": "국내", "url": "https://bbs.ruliweb.com/market/board/1020/rss"},
]
KEEP_HOURS = 72
UA = "Mozilla/5.0 (compatible; hotdeal-chuckchuck RSS reader; +https://hotdeal.chuckchuck.kr/about.html)"

FREE = r"(?:무료|무배|무료배송|free|0)"
NUM = r"(?:\d[\d,]*\d|\d)(?:\.\d+)?"


def _won(s):
    try:
        return int(float(s.replace(",", "")))
    except ValueError:
        return None


def parse_title(title):
    """제목에서 쇼핑몰, 가격, 배송비를 읽어요. 못 읽으면 None."""
    t = re.sub(r"\s+", " ", title).strip()
    m = re.match(r"^\[([^\]]{1,20})\]\s*(.*)$", t)
    shop, name = (m.group(1).strip(), m.group(2)) if m else ("", t)
    price = ship = None
    foreign = None
    # 해외 가격: $49.99, 149불, 36달러, jpy 53,800
    fm = re.search(r"(\$\s?" + NUM + r"|" + NUM + r"\s?(?:불|달러)|jpy\s?" + NUM + r"|" + NUM + r"\s?엔)", t, re.I)
    # (가격/배송비) 형태가 가장 흔해요: (68,400원/무료), (155,900/0), (8470원/무료)
    pm = re.search(r"\(\s*(" + NUM + r")\s*원?\s*/\s*(" + FREE + r"|" + NUM + r"\s*원?)[^)]*\)", t, re.I)
    if re.search(r"\(\s*무료\s*/", t):  # (무료/무료) 무료 배포
        price, ship = 0, 0
    elif pm and not fm:
        price = _won(pm.group(1))
        s = pm.group(2).strip()
        ship = 0 if re.fullmatch(FREE, s, re.I) else _won(re.sub(r"[^\d,]", "", s))
    elif not fm:
        wm = re.findall(r"(" + NUM + r")\s*원", t)
        if wm:
            price = _won(wm[-1])
            if re.search(r"무료배송|무배|무료\)|/\s*무료", t):
                ship = 0
    if fm:
        foreign = fm.group(1).replace(" ", "")
    if price is not None and 0 < price < 10:
        price = None
    # 제목 뒤 (가격/배송) 괄호는 이름에서 빼요
    clean = re.sub(r"\s*\([^)]*(?:원|무료|무배|/|%)[^)]*\)\s*$", "", name).strip()
    clean = re.sub(r"\s*\d[\d,]*\s*원\s*(?:\([^)]*\))?\s*$", "", clean).strip() or name
    return {"shop": shop, "name": clean, "price": price, "ship": ship,
            "total": price + ship if price is not None and ship is not None else None, "foreign": foreign}


def read_feed(xml_text, feed):
    root = ET.fromstring(xml_text)
    out = []
    for it in root.iter("item"):
        title = (it.findtext("title") or "").strip()
        link = (it.findtext("link") or "").strip().replace("http://", "https://", 1)
        if not title or not link:
            continue
        try:
            when = parsedate_to_datetime(it.findtext("pubDate") or "").astimezone(KST)
        except (TypeError, ValueError):
            continue
        d = parse_title(title)
        d.update({"title": title, "url": link, "source": feed["source"], "board": feed["board"],
                  "region": feed["region"], "cat": (it.findtext("category") or "").strip(),
                  "time": when.isoformat(timespec="minutes")})
        out.append(d)
    return out


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=20) as r:
        raw = r.read()
    for enc in ("utf-8", "euc-kr", "cp949"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            pass
    return raw.decode("utf-8", "replace")


LIVE = "https://hotdeal.chuckchuck.kr/community.json"


def previous():
    """지금 사이트에 떠 있는 목록. 가져오기가 잠깐 실패한 곳은 이걸로 채워요."""
    if OUT.exists():
        try:
            return json.loads(OUT.read_text(encoding="utf-8")).get("items", [])
        except ValueError:
            pass
    try:
        return json.loads(fetch(LIVE)).get("items", [])
    except Exception as ex:
        print(f"이전 목록 없음: {ex}")
        return []


def main():
    now = datetime.datetime.now(KST)
    items, failed = [], []
    for f in FEEDS:
        try:
            got = read_feed(fetch(f["url"]), f)
            print(f"{f['source']} {f['board']}: {len(got)}개")
            items += got
        except Exception as ex:  # 한 곳이 안 돼도 나머지는 보여줘요
            print(f"{f['source']} {f['board']}: 실패 {ex}", file=sys.stderr)
            failed.append((f["source"], f["board"]))
    if failed:
        old = [d for d in previous() if (d.get("source"), d.get("board")) in failed]
        print(f"실패한 곳은 이전 목록 {len(old)}개로 채워요")
        items += old
    cut = now - datetime.timedelta(hours=KEEP_HOURS)
    seen, keep = set(), []
    for d in sorted(items, key=lambda x: x["time"], reverse=True):
        if d["url"] in seen or datetime.datetime.fromisoformat(d["time"]) < cut:
            continue
        seen.add(d["url"])
        keep.append(d)
    OUT.write_text(json.dumps({"updated": now.isoformat(timespec="minutes"), "items": keep[:150]},
                              ensure_ascii=False, indent=1), encoding="utf-8")
    (ROOT / "site" / "community.json").write_text(OUT.read_text(encoding="utf-8"), encoding="utf-8")
    print(f"총 {len(keep[:150])}개 저장")


if __name__ == "__main__":
    main()
