"""
한국관광공사 국문 관광정보 서비스(KorService2 areaBasedList2)에서 place 후보를 모아
smart_travel_db.place 테이블 적재용 CSV를 만든다.

DB에 직접 쓰지 않는다. 결과는 CSV 파일로만 남기고, 실제 적재는 별도로 검토 후 수행한다.

서비스키는 TOUR_API_KEY 환경변수 또는 --key-file(기본 프로젝트 루트 .env)에서 읽는다.
data.go.kr에서 받은 "인증키(Encoding)" 그대로(이미 퍼센트 인코딩된 문자열)를 사용하며,
추가로 URL 인코딩하지 않는다. (다시 인코딩하면 이중 인코딩으로 인증이 깨진다.)

사용 예:
  .venv\\Scripts\\python.exe scripts\\collect_tourapi_place_csv.py --sido 서울특별시 \
      --out ..\\data\\place_tourapi_seoul.csv
"""
import argparse
import csv
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

try:
    import pymysql
except ImportError:
    pymysql = None

BASE = "https://apis.data.go.kr/B551011/KorService2/areaBasedList2"

# contentTypeId -> place_type (smarttraveler/tour/service/TourSyncService.java와 동일)
CONTENT_TYPE_TO_PLACE_TYPE = {
    "12": "ATTRACTION",
    "14": "CULTURE",
    "28": "LEISURE",
    "38": "SHOPPING",
    "39": "RESTAURANT",
}
# 파일럿 호출 한도를 아끼기 위한 타입별 상한(기존 Java 코드의 PILOT_CAP과 동일)
PILOT_CAP = {"12": 100, "14": 50, "28": 50, "38": 50, "39": 150}
PAGE_ROWS = 100

CSV_FIELDS = [
    "region_code", "region_id", "source_provider", "source_place_id", "place_type",
    "name", "address", "address_detail", "latitude", "longitude", "phone",
    "recommended_minutes", "is_market", "source_modified_at", "last_synced_at",
    "is_active", "verification_status",
]


def load_service_key(key_file: Path) -> str:
    import os
    env = os.environ.get("TOUR_API_KEY")
    if env and env.strip():
        return env.strip()
    text = key_file.read_text(encoding="utf-8").strip()
    if not text:
        raise SystemExit(f"서비스키가 비어 있음: {key_file}")
    return text


def fetch_page(service_key: str, l_dong_regn_cd: str, l_dong_signgu_cd: str,
                content_type_id: str, page_no: int, rows: int) -> dict:
    params = {
        "MobileOS": "ETC",
        "MobileApp": "smarttravel",
        "_type": "json",
        "lDongRegnCd": l_dong_regn_cd,
        "lDongSignguCd": l_dong_signgu_cd,
        "contentTypeId": content_type_id,
        "arrange": "C",
        "pageNo": str(page_no),
        "numOfRows": str(rows),
    }
    qs = "serviceKey=" + service_key + "&" + urllib.parse.urlencode(params)
    url = BASE + "?" + qs
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        body = resp.read().decode("utf-8")
    if "SERVICE_KEY_IS_NOT_REGISTERED" in body:
        raise RuntimeError("서비스키 미등록(활용신청 확인 필요)")
    if "LIMITED_NUMBER_OF_SERVICE_REQUESTS" in body:
        raise RuntimeError("하루 호출 한도 초과")
    data = json.loads(body)
    header = data.get("response", {}).get("header", {})
    code = header.get("resultCode", "")
    if code in ("03", "0003"):
        return {"totalCount": 0, "items": []}
    if code != "0000":
        raise RuntimeError(f"결과 코드 {code} {header.get('resultMsg', '')}")
    body_node = data.get("response", {}).get("body", {})
    total = int(body_node.get("totalCount", 0) or 0)
    items_node = body_node.get("items", "")
    if isinstance(items_node, dict):
        item = items_node.get("item", [])
        items = item if isinstance(item, list) else [item]
    else:
        items = []
    return {"totalCount": total, "items": items}


def is_market(place_type: str, sub_code, name) -> bool:
    name = name or ""
    by_category = sub_code == "SH06"
    by_name = ("시장" in name) and ("마트" not in name) and ("백화점" not in name) and ("면세" not in name)
    if place_type == "SHOPPING":
        return by_category or by_name
    if place_type == "ATTRACTION":
        return by_name
    return False


def recommended_minutes(place_type: str) -> int:
    return 60 if place_type in ("RESTAURANT", "SHOPPING") else 90


def parse_modified(value):
    if not value or len(value) != 14:
        return ""
    try:
        return datetime.strptime(value, "%Y%m%d%H%M%S").strftime("%Y-%m-%d %H:%M:%S")
    except ValueError:
        return ""


def to_decimal(value):
    if value in (None, ""):
        return ""
    try:
        return f"{float(value):.7f}"
    except ValueError:
        return ""


def fetch_regions(sido: str, db_host: str, db_user: str, db_password: str, db_name: str):
    if pymysql is None:
        raise SystemExit("pymysql이 필요합니다. ai-server/.venv의 python으로 실행하세요.")
    conn = pymysql.connect(host=db_host, user=db_user, password=db_password,
                            database=db_name, charset="utf8mb4")
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT region_id, region_code, full_name FROM region
                WHERE region_level='SIGUNGU' AND is_supported=1 AND abolished_at IS NULL
                  AND full_name LIKE %s
                ORDER BY region_code
                """,
                (sido + "%",),
            )
            return cur.fetchall()
    finally:
        conn.close()


def collect(service_key: str, regions, out_path: Path, sleep_sec: float):
    seen = set()
    rows_written = 0
    with out_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for region_id, region_code, full_name in regions:
            l_dong_regn_cd = region_code[:2]
            l_dong_signgu_cd = region_code[2:]
            print(f"== {full_name} ({region_code}) ==", file=sys.stderr)
            for content_type_id, place_type in CONTENT_TYPE_TO_PLACE_TYPE.items():
                cap = PILOT_CAP[content_type_id]
                ok = 0
                page_no = 1
                while ok < cap:
                    try:
                        page = fetch_page(service_key, l_dong_regn_cd, l_dong_signgu_cd,
                                           content_type_id, page_no, PAGE_ROWS)
                    except RuntimeError as e:
                        print(f"  [{place_type}] 호출 실패: {e}", file=sys.stderr)
                        break
                    total = page["totalCount"]
                    items = page["items"]
                    if not items:
                        break
                    for item in items:
                        if ok >= cap:
                            break
                        source_place_id = str(item.get("contentid") or "")
                        key = ("KTO_TOURAPI", source_place_id)
                        if not source_place_id or key in seen:
                            continue
                        seen.add(key)
                        name = (item.get("title") or "").strip()
                        sub_code = item.get("lclsSystm2")
                        row = {
                            "region_code": region_code,
                            "region_id": region_id,
                            "source_provider": "KTO_TOURAPI",
                            "source_place_id": source_place_id,
                            "place_type": place_type,
                            "name": name,
                            "address": (item.get("addr1") or "").strip(),
                            "address_detail": (item.get("addr2") or "").strip(),
                            "latitude": to_decimal(item.get("mapy")),
                            "longitude": to_decimal(item.get("mapx")),
                            "phone": (item.get("tel") or "").strip(),
                            "recommended_minutes": recommended_minutes(place_type),
                            "is_market": 1 if is_market(place_type, sub_code, name) else 0,
                            "source_modified_at": parse_modified(item.get("modifiedtime")),
                            "last_synced_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                            "is_active": 1,
                            "verification_status": "UNVERIFIED",
                        }
                        writer.writerow(row)
                        rows_written += 1
                        ok += 1
                    print(f"  [{place_type}] page {page_no}: {len(items)}건 (전체 {total}건, 누적 {ok}/{cap})",
                          file=sys.stderr)
                    if page_no * PAGE_ROWS >= total:
                        break
                    page_no += 1
                    time.sleep(sleep_sec)
                time.sleep(sleep_sec)
    return rows_written


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sido", default="서울특별시", help="full_name 접두사로 대상 시도를 지정 (기본: 서울특별시)")
    parser.add_argument("--out", default=None, help="출력 CSV 경로 (기본: ../data/place_tourapi_<시도>.csv)")
    parser.add_argument("--key-file", default=None,
                         help="서비스키 파일 경로 (기본: 프로젝트 루트 .env). TOUR_API_KEY 환경변수가 있으면 그것을 우선 사용")
    # parser.add_argument("--db-host", default="192.168.0.198")
    parser.add_argument("--db-host", default="localhost")
    parser.add_argument("--db-user", default="sixon")
    parser.add_argument("--db-password", default="123456")
    parser.add_argument("--db-name", default="smart_travel_db")
    parser.add_argument("--sleep", type=float, default=0.2, help="호출 사이 대기(초)")
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parents[2]
    key_file = Path(args.key_file) if args.key_file else repo_root / ".env"
    service_key = load_service_key(key_file)

    out_path = Path(args.out) if args.out else repo_root / "data" / f"place_tourapi_{args.sido}.csv"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    regions = fetch_regions(args.sido, args.db_host, args.db_user, args.db_password, args.db_name)
    if not regions:
        raise SystemExit(f"'{args.sido}'로 시작하는 지원 대상 시군구가 없습니다.")
    print(f"대상 지역 {len(regions)}개: " + ", ".join(r[2] for r in regions), file=sys.stderr)

    rows_written = collect(service_key, regions, out_path, args.sleep)
    print(f"완료: {rows_written}건 -> {out_path}", file=sys.stderr)


if __name__ == "__main__":
    main()
