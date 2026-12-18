#!/usr/bin/env python3
"""가격 갱신: 공식 API로 특가를 받아 data/deals.json을 갱신하고 가격 이력을 쌓아요.

- 스크래핑은 하지 않아요. 공식 API·제휴 프로그램만 써요.
- API 키가 없으면 그 출처는 건너뛰어요 (GitHub Secrets에 넣으면 켜져요).
- 하루 여러 번 돌아도 이력에는 그날의 가장 낮은 배송비 포함가 하나만 남겨요.
- 직접 고른 특가(data/picks.json)는 항상 포함해요. 가격을 자동으로 다시 확인할 수 없어서 이력은 쌓지 않아요.
"""
import json, os, time, hmac, hashlib, datetime, pathlib, urllib.request, urllib.parse

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
KST = datetime.timezone(datetime.timedelta(hours=9))

# 쿠팡 카테고리 베스트 (카테고리 번호는 쿠팡 파트너스 API 문서 기준, 승인 후 확인)
COUPANG_CATS = {
    "가전·디지털": 1016, "식품": 1012, "생활용품": 1014,
    "육아": 1011, "패션·뷰티": 1010, "반려동물": 1029,
}
COUPANG_BASE = "https://api-gateway.coupang.com"
COUPANG_PATH = "/v2/providers/affiliate_open_api/apis/openapi/v1"


def coupang_get(path, query=""):
    ak, sk = os.environ.get("COUPANG_ACCESS_KEY"), os.environ.get("COUPANG_SECRET_KEY")
    signed = datetime.datetime.now(datetime.timezone.utc).strftime("%y%m%dT%H%M%SZ")
    msg = signed + "GET" + path + query
    sig = hmac.new(sk.encode(), msg.encode(), hashlib.sha256).hexdigest()
    auth = f"CEA algorithm=HmacSHA256, access-key={ak}, signed-date={signed}, signature={sig}"
    url = COUPANG_BASE + path + ("?" + query if query else "")
    req = urllib.request.Request(url, headers={"Authorization": auth, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode())


def coupang_item(p, cat):
    # 쿠팡 응답에는 배송비 금액이 없고 로켓·무료배송 여부만 있어요.
    free = bool(p.get("isRocket") or p.get("isFreeShipping"))
    return {
        "id": f"coupang-{p['productId']}", "name": p["productName"], "cat": cat, "shop": "쿠팡",
        "deliv": "로켓배송" if p.get("isRocket") else ("무료배송" if free else "판매자 배송"),
        "price": int(p["productPrice"]), "ship": 0 if free else None,  # 모르면 None → 목록에서 빠짐
        "url": p["productUrl"], "image": p.get("productImage", ""),
    }


def fetch_coupang():
    if not (os.environ.get("COUPANG_ACCESS_KEY") and os.environ.get("COUPANG_SECRET_KEY")):
        print("쿠팡: API 키 없음, 건너뜀")
        return []
    out, calls = [], 0
    try:
        gold = coupang_get(COUPANG_PATH + "/products/goldbox", "subId=hotdeal")
        calls += 1
        for p in gold.get("data", [])[:20]:
            out.append(coupang_item(p, guess_cat(p.get("categoryName", ""))))
        for cat, cid in COUPANG_CATS.items():
            time.sleep(5)  # 1시간 30회 제한보다 한참 아래로 천천히
            res = coupang_get(f"{COUPANG_PATH}/products/bestcategories/{cid}", "limit=10&subId=hotdeal")
            calls += 1
            out += [coupang_item(p, cat) for p in res.get("data", [])[:10]]
    except Exception as ex:  # 하나가 실패해도 나머지 사이트는 그대로 만들어요
        print("쿠팡 오류:", ex)
    print(f"쿠팡: {calls}번 호출, {len(out)}개")
    return out


def guess_cat(name):
    for key, cat in [("가전", "가전·디지털"), ("디지털", "가전·디지털"), ("식품", "식품"), ("생활", "생활용품"),
                     ("주방", "생활용품"), ("출산", "육아"), ("유아", "육아"), ("뷰티", "패션·뷰티"),
                     ("패션", "패션·뷰티"), ("반려", "반려동물")]:
        if key in name:
            return cat
    return "생활용품"


def fetch_aliexpress():
    # 알리익스프레스 제휴 API: 가입·키 발급 후 연결 (해외직구 비교용, data/global.json)
    return []


def add_history(item, today):
    if item.get("ship") is None:
        return
    p = DATA / "history" / f"{item['id']}.json"
    h = json.loads(p.read_text(encoding="utf-8")) if p.exists() else []
    total = item["price"] + item["ship"]
    if h and h[-1]["date"] == today:
        if total < h[-1]["total"]:
            h[-1] = {"date": today, "price": item["price"], "ship": item["ship"], "total": total}
    else:
        h.append({"date": today, "price": item["price"], "ship": item["ship"], "total": total})
    p.write_text(json.dumps(h, ensure_ascii=False), encoding="utf-8")


def main():
    now = datetime.datetime.now(KST)
    today = now.strftime("%Y-%m-%d")
    picks = json.loads((DATA / "picks.json").read_text(encoding="utf-8")) if (DATA / "picks.json").exists() else []
    items, seen = [], set()
    for it in picks + fetch_coupang() + fetch_aliexpress():
        if it["id"] in seen:
            continue
        seen.add(it["id"])
        items.append(it)
        if not it["id"].startswith("pick-"):  # 직접 고른 특가는 가격을 자동으로 다시 확인하지 못해서 기록을 쌓지 않아요
            add_history(it, today)
    (DATA / "history").mkdir(exist_ok=True)
    (DATA / "deals.json").write_text(json.dumps({"updated": now.strftime("%m월 %d일 %H:%M"), "deals": items},
                                                ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"총 {len(items)}개 저장")


if __name__ == "__main__":
    main()
