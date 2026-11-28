"""농촌진흥청 국립원예특작과학원 과수재배변동정보 OpenAPI 수집 스크립트.

사용: python scripts/fetch_nihhs_api.py
환경변수(.env):
  - NIHHS_FRUIT_API_ENDPOINT (예: https://apis.data.go.kr/1390804/Nihhs_Fruit_Area3)
  - NIHHS_FRUIT_API_KEY
출력:
  - data/processed/nihhs_sgg_area.csv       (type_gb='전체', 시도·시군구별 연도별 재배면적)
  - data/processed/nihhs_variety_area.csv   (type_gb='품종별', 시도·시군구별 품종별 재배면적)
"""
from __future__ import annotations

import math
import os
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

ENDPOINT = os.getenv(
    "NIHHS_FRUIT_API_ENDPOINT",
    "https://apis.data.go.kr/1390804/Nihhs_Fruit_Area3",
).rstrip("/")
API_KEY = os.getenv("NIHHS_FRUIT_API_KEY", "").strip()
OPERATION_URL = f"{ENDPOINT}/ctlArea"

FIELDS = ["sido", "sgg", "year", "fs_gb", "fs_nm", "type_gb", "clt_area", "area_rate", "sido_p_area_od"]


def fetch_type(type_gb: str, page_size: int = 1000) -> pd.DataFrame:
    if not API_KEY:
        raise RuntimeError("NIHHS_FRUIT_API_KEY가 .env에 설정되어 있지 않습니다.")

    rows: list[dict[str, str]] = []
    page = 1
    total_pages = 1

    while page <= total_pages:
        resp = requests.get(
            OPERATION_URL,
            params={
                "serviceKey": API_KEY,
                "pageNo": page,
                "numOfRows": page_size,
                "type_gb": type_gb,
            },
            timeout=25,
        )
        resp.raise_for_status()
        root = ET.fromstring(resp.text)

        success = root.findtext(".//SuccessYN")
        if success != "Y":
            code = root.findtext(".//ReturnCode")
            raise RuntimeError(f"API 오류 (type_gb={type_gb}, page={page}, code={code})")

        if page == 1:
            total_count = int(root.findtext(".//totalCount") or "0")
            total_pages = max(1, math.ceil(total_count / page_size))
            print(f"[{type_gb}] totalCount={total_count:,} ({total_pages} pages)")

        for model in root.findall(".//Model"):
            rows.append({f: (model.findtext(f) or "").strip() for f in FIELDS})

        page += 1
        time.sleep(0.15)

    df = pd.DataFrame(rows)
    if not df.empty:
        df["year"] = pd.to_numeric(df["year"], errors="coerce").astype("Int64")
        df["clt_area"] = pd.to_numeric(df["clt_area"], errors="coerce")
        df["area_rate"] = pd.to_numeric(df["area_rate"], errors="coerce")
        df["sido_p_area_od"] = pd.to_numeric(df["sido_p_area_od"], errors="coerce")
    return df


def main() -> None:
    out_dir = ROOT / "data" / "processed"
    out_dir.mkdir(parents=True, exist_ok=True)

    df_all = fetch_type("전체")
    p_all = out_dir / "nihhs_sgg_area.csv"
    df_all.to_csv(p_all, index=False, encoding="utf-8-sig")
    print(f"Saved {p_all.relative_to(ROOT)} ({len(df_all):,} rows)")

    df_var = fetch_type("품종별")
    p_var = out_dir / "nihhs_variety_area.csv"
    df_var.to_csv(p_var, index=False, encoding="utf-8-sig")
    print(f"Saved {p_var.relative_to(ROOT)} ({len(df_var):,} rows)")


if __name__ == "__main__":
    main()
