"""농촌진흥청 국립농업과학원 토양도 기반 작물별 토양적성 통계정보 V2 수집 스크립트.

사용: python scripts/fetch_soil_api.py
환경변수(.env):
  - SOIL_API_KEY
  - SOIL_API_ENDPOINT (기본값: https://apis.data.go.kr/1390802/SoilEnviron/SoilFitStat/V2)
출력:
  - data/processed/soil_crop_suitability.csv (17개 시도 x 6대 과수 토양적성 면적 통계)
"""
from __future__ import annotations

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
    "SOIL_API_ENDPOINT",
    "https://apis.data.go.kr/1390802/SoilEnviron/SoilFitStat/V2",
).rstrip("/")
API_KEY = os.getenv("SOIL_API_KEY", "").strip()
OP_URL = f"{ENDPOINT}/getSoilCropFitInfo"

# 17개 시도 법정동코드 (특별자치도 개편 신/구 코드 모두 폴백 지원)
SIDO_CODES: dict[str, list[str]] = {
    "서울특별시": ["1100000000"],
    "부산광역시": ["2600000000"],
    "대구광역시": ["2700000000"],
    "인천광역시": ["2800000000"],
    "광주광역시": ["2900000000"],
    "대전광역시": ["3000000000"],
    "울산광역시": ["3100000000"],
    "세종특별자치시": ["3611000000", "3600000000"],
    "경기도": ["4100000000"],
    "강원특별자치도": ["5100000000", "4200000000"],
    "충청북도": ["4300000000"],
    "충청남도": ["4400000000"],
    "전북특별자치도": ["5200000000", "4500000000"],
    "전라남도": ["4600000000"],
    "경상북도": ["4700000000"],
    "경상남도": ["4800000000"],
    "제주특별자치도": ["5000000000"],
}

# Polaris 6대 과수 -> 농촌진흥청 토양적성작물코드 매핑
CROP_CODES: dict[str, str] = {
    "사과": "CR005",
    "배": "CR006",
    "포도": "CR007",
    "감귤": "CR008",
    "감": "CR012",      # 단감 토양적성 기준
    "복숭아": "CR013",
}


def query_one(stdg_cd: str, crop_cd: str, retries: int = 3) -> dict | None:
    for attempt in range(retries):
        resp = requests.get(
            OP_URL,
            params={"serviceKey": API_KEY, "STDG_CD": stdg_cd, "soil_Crop_CD": crop_cd},
            timeout=15,
        )
        txt = resp.text
        if "LIMITED_NUMBER" in txt:
            time.sleep(1.2 * (attempt + 1))
            continue
        root = ET.fromstring(txt)
        code = (root.findtext(".//result_Code") or "").strip()
        if code == "200" and root.find(".//item") is not None:
            it = root.find(".//item")
            return {
                "stdg_cd": (it.findtext("stdg_Cd") or stdg_cd).strip(),
                "bjd_nm": (it.findtext("bjd_Nm") or "").strip(),
                "soil_crop_cd": (it.findtext("soil_Crop_Cd") or crop_cd).strip(),
                "soil_crop_nm": (it.findtext("soil_Crop_Nm") or "").strip(),
                "high_suit_area": float(it.findtext("high_Suit_Area") or 0),
                "suit_area": float(it.findtext("suit_Area") or 0),
                "poss_area": float(it.findtext("poss_Area") or 0),
                "low_suit_area": float(it.findtext("low_Suit_Area") or 0),
                "etc_area": float(it.findtext("etc_Area") or 0),
            }
        return None
    return None


def main() -> None:
    if not API_KEY:
        raise RuntimeError("SOIL_API_KEY가 .env에 설정되어 있지 않습니다.")

    rows = []
    for crop, crop_cd in CROP_CODES.items():
        ok_cnt = 0
        for region, codes in SIDO_CODES.items():
            rec = None
            for cd in codes:
                rec = query_one(cd, crop_cd)
                time.sleep(0.28)
                if rec is not None:
                    break
            if rec is not None:
                rec["region"] = region
                rec["crop"] = crop
                rows.append(rec)
                ok_cnt += 1
        print(f"[{crop} / {crop_cd}] collected {ok_cnt}/{len(SIDO_CODES)} regions")

    df = pd.DataFrame(rows)
    cols = [
        "region", "crop", "stdg_cd", "bjd_nm", "soil_crop_cd", "soil_crop_nm",
        "high_suit_area", "suit_area", "poss_area", "low_suit_area", "etc_area",
    ]
    df = df[cols]
    out = ROOT / "data" / "processed" / "soil_crop_suitability.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False, encoding="utf-8-sig")
    print(f"Saved {out.relative_to(ROOT)} ({len(df)} rows)")


if __name__ == "__main__":
    main()
