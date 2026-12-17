# 핫딜척척

https://hotdeal.chuckchuck.kr — 여러 쇼핑몰 특가를 **배송비 포함가**로 모으고 가격 변동 그래프를 보여주는 사이트 (척척 시리즈, 운영: 로프트라이프)

## 구조
- `data/picks.json` 직접 고른 특가 (항목: id, name, cat, shop, deliv, price, ship, url, image, offers)
- `data/deals.json` 현재 특가 (update.py가 만듦), `data/history/<id>.json` 날짜별 배송비 포함가 기록
- `data/global.json` 해외직구 비교, `data/community.json` 커뮤니티 핫딜 (제목·링크만)
- `scripts/update.py` 공식 API로 가격 갱신 (스크래핑 X). 키는 GitHub Secrets: `COUPANG_ACCESS_KEY`, `COUPANG_SECRET_KEY`
- `scripts/build.py` data → site 정적 페이지
- `.github/workflows/pages.yml` 하루 3번(07:45, 12:00, 20:00 KST) 갱신 + GitHub Pages 배포

## 원칙
- 크게 보이는 가격은 항상 배송비 포함가, 그 아래 상품가 + 배송비
- 배송비를 모르는 상품은 순위·그래프에서 제외
- 모든 페이지에 제휴 수수료 고지
