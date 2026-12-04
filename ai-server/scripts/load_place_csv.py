"""
collect_tourapi_place_csv.py가 만든 CSV를 smart_travel_db.place 테이블에 적재한다.

기존 데이터는 지우지 않고 upsert만 한다. 유니크 키는 (source_provider, source_place_id)이며,
smarttraveler/tour/service/TourSyncService.java의 upsertPlace()와 같은 규칙을 따른다:
이름·유형·is_active는 항상 갱신하고, 주소·좌표·전화 등은 새 값이 있을 때만 덮어쓴다(COALESCE).

사용 예:
  .venv\\Scripts\\python.exe scripts\\load_place_csv.py --csv ..\\data\\place_tourapi_seoul.csv
"""
import argparse
import csv
from pathlib import Path

import pymysql


def blank_to_none(v):
    v = (v or "").strip()
    return v or None


UPSERT_SQL = """
INSERT INTO place(region_id, source_provider, source_place_id, place_type, name, address, address_detail,
  latitude, longitude, phone, recommended_minutes, is_market, source_modified_at, last_synced_at,
  is_active, created_at, updated_at, verification_status)
VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,NOW(),TRUE,NOW(),NOW(),%s)
ON DUPLICATE KEY UPDATE
  name=VALUES(name), place_type=VALUES(place_type),
  address=COALESCE(VALUES(address), address),
  address_detail=COALESCE(VALUES(address_detail), address_detail),
  latitude=COALESCE(VALUES(latitude), latitude),
  longitude=COALESCE(VALUES(longitude), longitude),
  phone=COALESCE(VALUES(phone), phone),
  recommended_minutes=COALESCE(recommended_minutes, VALUES(recommended_minutes)),
  is_market=VALUES(is_market),
  source_modified_at=COALESCE(VALUES(source_modified_at), source_modified_at),
  is_active=TRUE, last_synced_at=NOW(), updated_at=NOW()
"""


def load_rows(csv_path: Path):
    with csv_path.open(encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", required=True)
    parser.add_argument("--db-host", default="192.168.0.198")
    parser.add_argument("--db-user", default="sixon")
    parser.add_argument("--db-password", default="123456")
    parser.add_argument("--db-name", default="smart_travel_db")
    args = parser.parse_args()

    csv_path = Path(args.csv)
    conn = pymysql.connect(host=args.db_host, user=args.db_user, password=args.db_password,
                            database=args.db_name, charset="utf8mb4", autocommit=False)

    inserted = updated = unchanged = skipped = 0
    region_ids = set()
    try:
        with conn.cursor() as cur:
            # region_id 유효성(FK) 사전 확인
            cur.execute("SELECT region_id FROM region")
            valid_regions = {r[0] for r in cur.fetchall()}

            for row in load_rows(csv_path):
                region_id = int(row["region_id"])
                if region_id not in valid_regions:
                    skipped += 1
                    continue
                params = (
                    region_id,
                    row["source_provider"],
                    row["source_place_id"],
                    row["place_type"],
                    row["name"].strip(),
                    blank_to_none(row["address"]),
                    blank_to_none(row["address_detail"]),
                    blank_to_none(row["latitude"]),
                    blank_to_none(row["longitude"]),
                    blank_to_none(row["phone"]),
                    int(row["recommended_minutes"]) if row["recommended_minutes"] else None,
                    row["is_market"] in ("1", "true", "True"),
                    blank_to_none(row["source_modified_at"]),
                    row["verification_status"] or "UNVERIFIED",
                )
                cur.execute(UPSERT_SQL, params)
                region_ids.add(region_id)
                # MySQL: INSERT=1행, UPDATE(값 변경)=2행, UPDATE(값 동일)=0행
                if cur.rowcount == 1:
                    inserted += 1
                elif cur.rowcount == 2:
                    updated += 1
                else:
                    unchanged += 1
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    print(f"신규 {inserted}건 / 갱신 {updated}건 / 변경없음 {unchanged}건 / FK 없음 건너뜀 {skipped}건")
    print(f"대상 region_id: {sorted(region_ids)}")


if __name__ == "__main__":
    main()
