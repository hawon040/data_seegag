# Polaris 보고서 작성 가이드 (팀원 공유용)

본 문서는 과제 보고서(15페이지) 작성 시 **필수 기재 항목**, **그래프 10종별 설명 초안**, **시각화 코드 및 고해상도 이미지 위치**를 한눈에 찾기 위해 정리한 안내서입니다.

---

## 1. 보고서 1페이지 필수 기재 항목 요약

| 필수 항목 | 기재 내용 |
|---|---|
| **(1) 스토리 요약** | 1985–2025년 KOSIS 시도별 과실생산량, 농촌진흥청 국립원예특작과학원 시군구 API(1982–2007), 국립농업과학원 토양도 작물별 토양적성 API V2를 결합해 **대한민국 6대 과수(사과·배·복숭아·포도·감귤·감)의 재배지 북상·고랭지 이동(예: 강원 사과 급증, 경북 영천·경산→청송·영주 내부 이동)**과 **토양 적성 기반**, **2060년 추세 외삽**을 다각도로 분석·시각화 |
| **(2) 사용한 패키지** | **Python**: `pandas`, `numpy`, `matplotlib`, `seaborn`, `plotly`, `requests`, `python-dotenv`<br>**Web 대시보드**: `Chart.js 4.4.1`, Custom SVG Choropleth (Vanilla HTML/CSS/JS) |
| **(3) 서로 다른 종류로 적용한 그래프 수** | **웹 대시보드 총 10개 (서로 다른 9종)**: 선 그래프, 그룹 막대 그래프, 100% 누적 막대 그래프, 히트맵, 산점도, 박스플롯, 히스토그램, 이중 링 도넛 차트, 코로플레스 지도<br>**Python 노트북 총 11개 (버블 차트·스몰 멀티플·가로 누적 막대 추가 → 총 10종 이상)** |
| **(3-2) 게시 형태** | **웹페이지 게시 버전**(Vercel 정적 배포: `polaris-crop.vercel.app`) + **VS Code Python/Jupyter 출력 화면** 병행 |
| **(4) Docker / GitHub 사용 여부** | **GitHub 사용** (`hawon040/data_seegag`, 브랜치 기반 협업) / **Docker 미사용** (정적 웹 Vercel 배포 + Python `.venv` 가상환경) |

---

## 2. 그래프별 시각화 코드 · 이미지 · 핵심 해석 안내

보고서에 바로 삽입할 수 있는 **200 DPI 고해상도 PNG**는 [`outputs/charts/`](outputs/charts/)에, 모든 Python 시각화 코드와 출력 결과는 [`notebooks/fruit_shift_analysis.ipynb`](notebooks/fruit_shift_analysis.ipynb)에 정리되어 있습니다. *(GitHub에서 `.ipynb` 파일을 클릭하면 코드와 차트를 브라우저에서 바로 볼 수 있습니다.)*

| 번호 | 그래프 유형 | 웹 대시보드 페이지 | 고해상도 이미지 (보고서 첨부용) | 데이터 출처 | 핵심 인사이트 요약 |
|---|---|---|---|---|---|
| **GRAPH 01** | 다중 선 그래프 | `trend.html` | `outputs/charts/graph_01_apple_trend_line.png` | KOSIS (1985–2025) | 전국 사과 면적은 40년간 `-12%` 감소했으나 강원은 2005→2025년 **13.6배(144→1,953ha)** 급증 |
| **GRAPH 02** | 그룹 막대 그래프 | `trend.html` | `outputs/charts/graph_02_share_change_bar.png` | KOSIS (1985 vs 2025) | 1985 대비 2025년 전국 비중 상승 상위(경남·강원·전북)와 하락 상위(충남·경기) 지역 비교 |
| **GRAPH 03** | 100% 누적 막대 | `trend.html` | `outputs/charts/graph_03_stacked_share.png` | KOSIS (1985–2025) | 경북의 주산지 유지 속 강원·전북·경남 비중 확대에 따른 지역 다변화 확인 |
| **GRAPH 04** | 선 그래프 / 스몰 멀티플 | `trend.html` | `outputs/charts/graph_04_centroid_latitude_grid.png` | KOSIS (1985–2025) | 6대 과수별 재배면적 가중 평균 위도 이동(복숭아 `+0.16°N`, 감 `+0.17°N` 북상 등) |
| **GRAPH 05** | 히트맵 | `analysis.html` | `outputs/charts/graph_05_heatmap_index.png` | KOSIS (첫 기록=100) | 지역별 초기 대비 증감 지수 비교(강원 `225`, 경남 `280` 급증 vs 경기 `21`, 충남 `38` 축소) |
| **GRAPH 06** | 산점도 (+회귀선) | `analysis.html` | `outputs/charts/graph_06_lat_scatter.png` | KOSIS (위도 vs 변화율) | 고위도(강원) 및 고랭지 내륙 분지(경남 거창·밀양, 전북 장수·무주) 중심 성장 확인 |
| **GRAPH 07** | **박스플롯** (+스트립플롯) | `analysis.html` | `outputs/charts/graph_07_sgg_boxplot.png` | **NIHHS API** (1982–2007, 155개 시군구) | 시도 합계에 가려진 **도 내부 대이동** 입증 — 경북 **청송군(+1,515ha)·의성군(+884ha)** 급증 vs **영천시(-1,453ha)·군위군(-1,304ha)** 급감 |
| **GRAPH 08** | **히스토그램** (+KDE) | `analysis.html` | `outputs/charts/graph_08_sgg_histogram.png` | **NIHHS API** (1982–2007, 142개 시군구) | 142개 시군구 중 115개(81%) 감소·27개만 증가하며 오른쪽 긴 꼬리 형성 → **소수 고랭지 적지 집중화** |
| **GRAPH 09** | **이중 링 도넛** | `analysis.html` | `outputs/charts/graph_09_zone_donut.png` | KOSIS + 선형 추세 외삽 | 북부·중부·남부·제주 위도권역 비중 변화 (`1985 vs 2025` 및 `2060 추세 외삽` 비교) |
| **GRAPH 09B** | **토양적성 도넛 + 가로 누적 막대** | `analysis.html` (GRAPH 09 기본 탭) | `outputs/charts/graph_09b_soil_suitability.png` | **토양도 API V2** (15개 시도) | 전국 사과 토양적성(최적지 `7.5%`·적지 `3.9%`), **강원이 전국 4위(10.8만 ha)** 적지 보유 → 북상 가능성의 토양적 근거 |
| **GRAPH 10** | 코로플레스 지도 (웹) / 생산성 버블 차트 (Python) | `map.html` | `outputs/charts/graph_10_productivity_bubble.png` | KOSIS (1985–2060 / 2025 생산성) | 웹: 1985–2060 시도별 비중 지도 애니메이션 / Python: 재배면적 × 10a당 생산량(kg) × 생산량(톤) 3변수 분석 |

---

## 3. 데이터 수집 · 전처리 · 시각화 코드 위치

* **과수재배변동정보 API 수집**: [`scripts/fetch_nihhs_api.py`](scripts/fetch_nihhs_api.py) → `data/processed/nihhs_sgg_area.csv`, `nihhs_variety_area.csv`
* **토양도 작물별 토양적성 API V2 수집**: [`scripts/fetch_soil_api.py`](scripts/fetch_soil_api.py) → `data/processed/soil_crop_suitability.csv`
* **통합 전처리 (CSV + 2개 API → 웹 JSON/JS)**: [`scripts/prepare_data.py`](scripts/prepare_data.py) → `docs/data.js`, `docs/data.json`
* **Python 탐색·시각화 노트북**: [`notebooks/fruit_shift_analysis.ipynb`](notebooks/fruit_shift_analysis.ipynb)
* **웹 대시보드 소스**: [`docs/`](docs/) (`index.html`, `trend.html`, `map.html`, `analysis.html`, `about.html`, `assets/site.js`, `assets/site.css`)

> **참고 (데이터 한계 및 보완 설명용)**
> 농촌진흥청 과수재배변동정보 API는 시군구 단위 데이터를 1982–2007년(5년 주기)까지만 개방하고 2011년 이후는 시도 단위만 제공합니다. 이에 본 프로젝트는 **KOSIS 최신 시도 통계(1985–2025)**, **과수재배변동정보 API 시군구 데이터(1982–2007)**, **토양도 작물별 토양적성 API V2**를 상호 보완해 분석의 시공간적 완성도를 높였습니다.

---

## 4. 로컬에서 다시 실행하는 방법 (선택 사항)

이미 수집된 CSV(`data/processed/`)와 차트 이미지(`outputs/charts/`)가 저장되어 있어 **별도 API 키 없이도** 노트북과 웹 대시보드를 바로 열 수 있습니다.

```powershell
# 1) 가상환경 생성 및 패키지 설치
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt

# 2) 웹 대시보드 로컬 미리보기
.venv\Scripts\python.exe -m http.server 8000 --directory docs
# 브라우저에서 http://localhost:8000 접속
```
