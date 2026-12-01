# 통계 요약 파일(토지매핑 / 단독다가구 / 일반건물)을 연도별 파일로 나누는 스크립트.
# 원본파일명의 "_YYYY_" 부분에서 연도를 추출해 나누며, 연도가 없는 행("평균" 등)은 제외한다.
# 연도별 파일 맨 아래에는 해당 연도 성공률의 단순 평균을 "평균" 행으로 새로 계산해 붙인다.
# - 토지매핑   : 원본파일명, 전체거래 성공률               -> 연도별 8개 파일
# - 단독다가구 : 원본파일명, 전체 대비 좌표 매칭 성공률    -> 연도별 8개 파일
# - 일반건물   : 원본파일명, 전체 대비 좌표 매칭 성공률    -> 유형(공장창고등/상업업무용) x 연도별 16개 파일
import os
import re
import sys

import pandas as pd

if sys.stdout.encoding.lower() != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8")

RAW_DIR = r"D:\dev\data\raw\statistics"
OUT_BASE_DIR = r"D:\dev\data\processed\traded_whole\statistics"

LAND_FILE = os.path.join(RAW_DIR, "통계_요약_토지매핑.xlsx")
HOUSE_FILE = os.path.join(RAW_DIR, "통계_요약_단독다가구_좌표추가.xlsx")
GENERAL_BUILDING_FILE = os.path.join(RAW_DIR, "통계_요약_일반건물_좌표추가.xlsx")

LAND_OUT_DIR = os.path.join(OUT_BASE_DIR, "land")
HOUSE_OUT_DIR = os.path.join(OUT_BASE_DIR, "house")
GENERAL_BUILDING_OUT_DIR = os.path.join(OUT_BASE_DIR, "general_building")

FILE_NAME_COL = "원본파일명"
LAND_RATE_COL = "전체거래 성공률"
COORD_RATE_COL = "전체 대비 좌표 매칭 성공률"

# 일반건물 원본파일명에 들어있는 건물 유형
GENERAL_BUILDING_TYPES = ["공장창고등", "상업업무용"]

YEAR_PATTERN = re.compile(r"_(\d{4})_")


# 원본파일명에서 연도(YYYY)를 추출한다. 연도가 없으면 None.
def extract_year(file_name):
    m = YEAR_PATTERN.search(str(file_name))
    return m.group(1) if m else None


# 일반건물 원본파일명에서 건물 유형(공장창고등/상업업무용)을 추출한다. 없으면 None.
def extract_building_type(file_name):
    for t in GENERAL_BUILDING_TYPES:
        if f"_{t}_" in str(file_name):
            return t
    return None


# 통계 파일을 읽어 필요한 컬럼만 남기고 연도 컬럼을 붙인다. (연도 없는 평균 행 등은 제외)
def load_stats(path, rate_col):
    df = pd.read_excel(path, engine="openpyxl")
    df = df[[FILE_NAME_COL, rate_col]].copy()
    df["_year"] = df[FILE_NAME_COL].map(extract_year)
    return df[df["_year"].notna()].reset_index(drop=True)


# 성공률 컬럼("82.6%" 형태)의 단순 평균을 구해 맨 아래에 "평균" 행을 붙인다.
def append_average_row(df):
    rate_col = [c for c in df.columns if c != FILE_NAME_COL][0]
    rates = pd.to_numeric(df[rate_col].astype(str).str.rstrip("%"), errors="coerce")
    avg_row = pd.DataFrame({FILE_NAME_COL: ["평균"], rate_col: [f"{rates.mean():.1f}%"]})
    return pd.concat([df, avg_row], ignore_index=True)


# 연도별로 나눠서 out_dir에 "{prefix}_{연도}.xlsx"로 저장한다. (맨 아래에 평균 행 포함)
def save_by_year(df, out_dir, prefix):
    os.makedirs(out_dir, exist_ok=True)
    count = 0
    for year, g in sorted(df.groupby("_year"), key=lambda x: x[0]):
        out_path = os.path.join(out_dir, f"{prefix}_{year}.xlsx")
        append_average_row(g.drop(columns=["_year"])).to_excel(out_path, index=False)
        print(f"  저장: {out_path} ({len(g)}행)")
        count += 1
    return count


# 토지매핑: 원본파일명, 전체거래 성공률 -> 연도별 분리
def split_land():
    print("[토지매핑]")
    df = load_stats(LAND_FILE, LAND_RATE_COL)
    n = save_by_year(df, LAND_OUT_DIR, "통계_요약_토지매핑")
    print(f"  -> {n}개 파일 생성")


# 단독다가구: 원본파일명, 전체 대비 좌표 매칭 성공률 -> 연도별 분리
def split_house():
    print("[단독다가구]")
    df = load_stats(HOUSE_FILE, COORD_RATE_COL)
    n = save_by_year(df, HOUSE_OUT_DIR, "통계_요약_단독다가구")
    print(f"  -> {n}개 파일 생성")


# 일반건물: 원본파일명, 전체 대비 좌표 매칭 성공률 -> 건물 유형(공장창고등/상업업무용) x 연도별 분리
def split_general_building():
    print("[일반건물]")
    df = load_stats(GENERAL_BUILDING_FILE, COORD_RATE_COL)
    df["_type"] = df[FILE_NAME_COL].map(extract_building_type)

    unknown = df[df["_type"].isna()]
    if not unknown.empty:
        print(f"  경고: 건물 유형을 알 수 없는 행 {len(unknown)}개 제외")
        print(unknown[FILE_NAME_COL].to_string())

    total = 0
    for t in GENERAL_BUILDING_TYPES:
        sub = df[df["_type"] == t].drop(columns=["_type"])
        total += save_by_year(sub, GENERAL_BUILDING_OUT_DIR, f"통계_요약_일반건물_{t}")
    print(f"  -> {total}개 파일 생성")


def main():
    split_land()
    split_house()
    split_general_building()


if __name__ == "__main__":
    main()
