"""과실생산량 CSV(wide) + NIHHS 시군구 API 데이터 -> 시각화용 JSON/JS 생성.

사용: python scripts/prepare_data.py
입력:
  - data/과실생산량_성과수미과수__*.csv     (KOSIS, 시도별 / 1985·1995·2005·2015·2025)
  - data/processed/nihhs_sgg_area.csv      (선택, 국립원예특작과학원 과수재배변동정보 API)
출력:
  - data/processed/fruit_long.csv
  - docs/data.json
  - docs/data.js
"""
import glob
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent

# 시도 대표 위도(근사값, 행정구역 중심 부근). 재배 무게중심 위도 계산용 — 정밀 좌표 아님.
LAT = {
    "서울특별시": 37.57, "부산광역시": 35.18, "대구광역시": 35.87, "인천광역시": 37.46,
    "광주광역시": 35.16, "대전광역시": 36.35, "울산광역시": 35.54, "세종특별자치시": 36.48,
    "경기도": 37.40, "강원특별자치도": 37.80, "충청북도": 36.80, "충청남도": 36.50,
    "전북특별자치도": 35.70, "전라남도": 34.90, "경상북도": 36.40, "경상남도": 35.40,
    "제주특별자치도": 33.40,
}

# 위도 기반 기후 권역 분류 (GRAPH 09 도넛 차트용)
ZONE_MAP = {
    "강원특별자치도": "북부권 (37°N+)",
    "경기도": "북부권 (37°N+)",
    "서울특별시": "북부권 (37°N+)",
    "인천광역시": "북부권 (37°N+)",
    "충청북도": "중부권 (36~37°N)",
    "충청남도": "중부권 (36~37°N)",
    "경상북도": "중부권 (36~37°N)",
    "대전광역시": "중부권 (36~37°N)",
    "세종특별자치시": "중부권 (36~37°N)",
    "전북특별자치도": "남부권 (34~36°N)",
    "전라남도": "남부권 (34~36°N)",
    "경상남도": "남부권 (34~36°N)",
    "대구광역시": "남부권 (34~36°N)",
    "부산광역시": "남부권 (34~36°N)",
    "울산광역시": "남부권 (34~36°N)",
    "광주광역시": "남부권 (34~36°N)",
    "제주특별자치도": "제주권 (34°N 미만)",
}

ZONE_ORDER = ["북부권 (37°N+)", "중부권 (36~37°N)", "남부권 (34~36°N)", "제주권 (34°N 미만)"]

SIDO_ORDER = [
    "강원특별자치도", "경기도", "충청북도", "충청남도",
    "경상북도", "전북특별자치도", "경상남도", "전라남도",
]


def load_long() -> pd.DataFrame:
    path = sorted(glob.glob(str(ROOT / "data" / "과실생산량_*.csv")))[0]
    raw = pd.read_csv(path, encoding="utf-8-sig", header=None)
    years = raw.iloc[0, 2:].astype(int).tolist()
    items = raw.iloc[1, 2:].tolist()
    rows = []
    for _, r in raw.iloc[2:].iterrows():
        sido1, sido2 = r[0], r[1]
        if sido1 == "전국":
            continue
        # 전남광주통합특별시는 광주/전남 행이 따로 있어 sido2를 지역명으로 사용
        region = sido2 if sido1 == "전남광주통합특별시" else sido1
        for y, item, v in zip(years, items, r.iloc[2:]):
            crop, metric = item.split(":", 1)
            val = pd.to_numeric(v, errors="coerce")
            rows.append((region, y, crop, metric, val))
    return pd.DataFrame(rows, columns=["region", "year", "crop", "metric", "value"])


def build_metric_series(
    df: pd.DataFrame, metric_name: str, crops: list[str], regions: list[str], years: list[int]
) -> dict:
    sub_m = df[df.metric == metric_name]
    out = {}
    for c in crops + ["합계"]:
        sub = (
            sub_m[sub_m.crop == c]
            .pivot_table(index="region", columns="year", values="value")
            .reindex(index=regions, columns=years)
        )
        out[c] = {
            reg: [None if pd.isna(v) else float(v) for v in sub.loc[reg].tolist()]
            for reg in regions
            if sub.loc[reg].notna().any()
        }
    return out


def build_sgg_shift() -> tuple[dict, dict]:
    """NIHHS 과수재배변동정보 API(nihhs_sgg_area.csv)에서 시군구 변화 통계 및 연도별 시도 데이터 추출."""
    p = ROOT / "data" / "processed" / "nihhs_sgg_area.csv"
    if not p.exists():
        return {}, {}

    df = pd.read_csv(p, encoding="utf-8-sig")
    df["clt_area"] = pd.to_numeric(df["clt_area"], errors="coerce")
    df["year"] = pd.to_numeric(df["year"], errors="coerce")

    # 1) 시군구 단위 변화 통계 (1982 -> 2007)
    sgg = df[df["sgg"].notna() & (df["sgg"] != "전체") & (df["sgg"].str.strip() != "")]
    sgg_shift = {}
    for crop in ["사과", "배", "복숭아", "포도", "감", "감귤"]:
        c = sgg[sgg["fs_gb"] == crop]
        if c.empty:
            continue
        piv = c.pivot_table(index=["sido", "sgg"], columns="year", values="clt_area").fillna(0.0)
        y0, y1 = int(piv.columns.min()), int(piv.columns.max())
        active = piv[(piv[y0] >= 1.0) | (piv[y1] >= 1.0)].copy()
        active["diff"] = active[y1] - active[y0]

        by_sido = []
        for sido in SIDO_ORDER:
            if sido not in active.index.get_level_values(0):
                continue
            sub = active.loc[sido]
            vals = sub["diff"].values.astype(float)
            if len(vals) == 0:
                continue
            q1, med, q3 = [float(x) for x in np.percentile(vals, [25, 50, 75])]
            iqr = q3 - q1
            low_f, high_f = q1 - 1.5 * iqr, q3 + 1.5 * iqr
            inliers = vals[(vals >= low_f) & (vals <= high_f)]
            w_min = float(inliers.min()) if len(inliers) else float(vals.min())
            w_max = float(inliers.max()) if len(inliers) else float(vals.max())

            outliers = [
                {"sgg": str(idx), "diff": round(float(row["diff"]), 1), "start": round(float(row[y0]), 1), "end": round(float(row[y1]), 1)}
                for idx, row in sub.iterrows()
                if row["diff"] < low_f or row["diff"] > high_f
            ]
            top_idx = sub["diff"].idxmax()
            bot_idx = sub["diff"].idxmin()
            by_sido.append({
                "sido": sido,
                "count": int(len(vals)),
                "min": round(float(vals.min()), 1),
                "w_min": round(w_min, 1),
                "q1": round(q1, 1),
                "med": round(med, 1),
                "q3": round(q3, 1),
                "w_max": round(w_max, 1),
                "max": round(float(vals.max()), 1),
                "mean": round(float(vals.mean()), 1),
                "outliers": outliers,
                "top": {"sgg": str(top_idx), "diff": round(float(sub.loc[top_idx, "diff"]), 1)},
                "bot": {"sgg": str(bot_idx), "diff": round(float(sub.loc[bot_idx, "diff"]), 1)},
            })

        all_items = [
            {
                "sido": str(sido_name),
                "sgg": str(sgg_name),
                "start": round(float(row[y0]), 1),
                "end": round(float(row[y1]), 1),
                "diff": round(float(row["diff"]), 1),
            }
            for (sido_name, sgg_name), row in active.iterrows()
        ]
        all_items.sort(key=lambda x: x["diff"], reverse=True)

        sgg_shift[crop] = {
            "y0": y0,
            "y1": y1,
            "active_count": len(all_items),
            "up_count": sum(1 for x in all_items if x["diff"] > 0),
            "dn_count": sum(1 for x in all_items if x["diff"] < 0),
            "median_diff": round(float(active["diff"].median()), 1),
            "by_sido": by_sido,
            "items": all_items,
        }

    # 2) 연도별 시도 데이터 (2011~2025, 감귤 등 시군구 미제공 작물 및 연차 분석용)
    is_sido_total = df["sgg"].isna() | (df["sgg"] == "전체") | (df["sgg"].astype(str).str.strip() == "")
    ann = df[is_sido_total & (df["year"] >= 2011) & (df["year"] <= 2025)]
    annual_sido = {}
    ann_years = sorted(int(y) for y in ann["year"].dropna().unique())
    for crop in ["사과", "배", "복숭아", "포도", "감", "감귤"]:
        sub = ann[ann["fs_gb"] == crop]
        if sub.empty:
            continue
        piv = sub.pivot_table(index="sido", columns="year", values="clt_area").reindex(columns=ann_years)
        annual_sido[crop] = {
            "years": ann_years,
            "sidos": {
                sido: [None if pd.isna(v) else round(float(v), 1) for v in piv.loc[sido].tolist()]
                for sido in piv.index
                if piv.loc[sido].notna().any()
            },
        }

    return sgg_shift, annual_sido


def build_soil_suitability() -> dict:
    """농촌진흥청 토양도 기반 작물별 토양적성 통계정보 V2 (soil_crop_suitability.csv) 요약."""
    p = ROOT / "data" / "processed" / "soil_crop_suitability.csv"
    if not p.exists():
        return {}
    df = pd.read_csv(p, encoding="utf-8-sig")
    out = {}
    for crop, sub in df.groupby("crop"):
        hi = float(sub["high_suit_area"].sum())
        su = float(sub["suit_area"].sum())
        po = float(sub["poss_area"].sum())
        lo = float(sub["low_suit_area"].sum())
        tot = hi + su + po + lo
        sub2 = sub.copy()
        sub2["best"] = sub2["high_suit_area"] + sub2["suit_area"]
        top_reg = [
            {
                "region": str(r["region"]),
                "high": round(float(r["high_suit_area"]), 1),
                "suit": round(float(r["suit_area"]), 1),
                "best": round(float(r["best"]), 1),
            }
            for _, r in sub2.sort_values("best", ascending=False).head(5).iterrows()
            if r["best"] > 0
        ]
        out[str(crop)] = {
            "soil_crop_nm": str(sub["soil_crop_nm"].iloc[0]),
            "region_count": int(sub["region"].nunique()),
            "total_eval": round(tot, 1),
            "grades": {
                "최적지": round(hi, 1),
                "적지": round(su, 1),
                "가능지": round(po, 1),
                "저위생산지": round(lo, 1),
            },
            "top_regions": top_reg,
        }
    return out


def main() -> None:
    df = load_long()
    out_csv = ROOT / "data" / "processed"
    out_csv.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_csv / "fruit_long.csv", index=False, encoding="utf-8-sig")

    area = df[df.metric == "면적 (ha)"]
    crops = [c for c in area.crop.unique() if c not in ("합계",)]
    years = sorted(area.year.unique().tolist())
    regions = sorted(area.region.unique().tolist())

    series = build_metric_series(df, "면적 (ha)", crops, regions, years)
    production = build_metric_series(df, "생산량 (톤)", crops, regions, years)
    yield_10a = build_metric_series(df, "10a당 생산량 (kg)", crops, regions, years)

    # 재배면적 가중 평균 위도 (북상 지표)
    centroid = {}
    for c in crops:
        sub = (
            area[area.crop == c]
            .pivot_table(index="region", columns="year", values="value")
            .reindex(index=regions, columns=years)
            .fillna(0)
        )
        vals = []
        for y in years:
            tot = float(sub[y].sum())
            vals.append(round(sum(sub.loc[r, y] * LAT[r] for r in regions) / tot, 3) if tot > 0 else None)
        centroid[c] = vals

    sgg_shift, annual_sido = build_sgg_shift()
    soil_suitability = build_soil_suitability()

    payload = {
        "years": years,
        "regions": regions,
        "crops": crops,
        "area": series,
        "production": production,
        "yield_10a": yield_10a,
        "centroid_lat": centroid,
        "lat": LAT,
        "zone_map": ZONE_MAP,
        "zone_order": ZONE_ORDER,
        "sgg_shift": sgg_shift,
        "annual_sido": annual_sido,
        "soil_suitability": soil_suitability,
        "source": "KOSIS 농작물생산조사 & 국립원예특작과학원 과수재배변동정보 API & 국립농업과학원 작물별 토양적성 통계 API V2",
    }
    (ROOT / "docs").mkdir(exist_ok=True)
    text = json.dumps(payload, ensure_ascii=False)
    (ROOT / "docs" / "data.json").write_text(text, encoding="utf-8")
    # file:// 로 index.html을 바로 열어도 동작하도록 JS 형태로도 저장
    (ROOT / "docs" / "data.js").write_text("window.FRUIT_DATA = " + text + ";", encoding="utf-8")
    print("crops:", crops)
    print("apple centroid lat:", dict(zip(years, centroid["사과"])))
    print("sgg_shift crops:", list(sgg_shift.keys()))
    print("data.js size:", round((ROOT / "docs" / "data.js").stat().st_size / 1024, 1), "KB")


if __name__ == "__main__":
    main()
