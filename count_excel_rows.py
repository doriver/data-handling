import argparse
import csv
import sys
import warnings
from collections import defaultdict
from pathlib import Path

import openpyxl

# openpyxl 의 "Workbook contains no default style" 경고 무시
warnings.filterwarnings("ignore", category=UserWarning, module="openpyxl")

DEFAULT_ROOT = Path(r"D:\dev\data\raw")
EXCEL_EXTS = {".xlsx", ".xlsm"}
HEADER_FIRST_CELL = "NO"


# 시트 하나의 데이터 행 개수를 센다.
# 첫 번째 셀이 'NO' 인 헤더 행을 찾고, 그 아래에서 첫 번째 셀이 비어있지 않은 행만 데이터로 센다.
# 헤더를 찾지 못하면 비어있지 않은 모든 행을 센다.
def count_sheet_rows(ws) -> int:
    ws.reset_dimensions()  # read_only 모드에서 잘못된 dimension 정보로 1행만 읽히는 문제 방지
    header_found = False
    data_count = 0
    non_empty_count = 0

    for row in ws.iter_rows(values_only=True):
        if not row:
            continue
        first = row[0]
        if any(v not in (None, "") for v in row):
            non_empty_count += 1

        if not header_found:
            if isinstance(first, str) and first.strip().upper() == HEADER_FIRST_CELL:
                header_found = True
            continue

        if first not in (None, ""):
            data_count += 1

    return data_count if header_found else non_empty_count


# 엑셀 파일 하나의 시트별 데이터 개수를 dict 로 반환한다.
def count_file_rows(path: Path) -> dict[str, int]:
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        return {ws.title: count_sheet_rows(ws) for ws in wb.worksheets}
    finally:
        wb.close()


def main():
    parser = argparse.ArgumentParser(description="하위 경로 엑셀 파일들의 데이터 개수 집계")
    parser.add_argument("root", nargs="?", default=str(DEFAULT_ROOT), help="검색할 최상위 경로")
    parser.add_argument("-o", "--output", help="파일별 결과를 저장할 CSV 경로 (선택)")
    args = parser.parse_args()

    root = Path(args.root)
    if not root.exists():
        print(f"경로가 없습니다: {root}")
        sys.exit(1)

    # 엑셀이 열려 있을 때 생기는 임시파일(~$xxx.xlsx) 제외
    files = sorted(
        p for p in root.rglob("*")
        if p.is_file() and p.suffix.lower() in EXCEL_EXTS and not p.name.startswith("~$")
    )
    print(f"엑셀 파일 {len(files)}개 발견: {root}\n")

    results = []  # (상대경로, 개수)
    folder_totals = defaultdict(int)
    failed = []

    for i, path in enumerate(files, 1):
        rel = path.relative_to(root)
        try:
            sheet_counts = count_file_rows(path)
        except Exception as e:
            failed.append((rel, e))
            print(f"[{i}/{len(files)}] 실패 {rel}: {e}")
            continue

        count = sum(sheet_counts.values())
        results.append((rel, count))
        folder_totals[str(rel.parent)] += count
        print(f"[{i}/{len(files)}] {rel}: {count:,}")

    total = sum(c for _, c in results)

    print("\n===== 폴더별 합계 =====")
    for folder, cnt in sorted(folder_totals.items()):
        print(f"{folder}: {cnt:,}")
    print(f"\n전체 데이터 개수: {total:,} (파일 {len(results)}개)")
    if failed:
        print(f"읽기 실패 파일: {len(failed)}개")

    if args.output:
        with open(args.output, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(["file", "count"])
            writer.writerows((str(rel), cnt) for rel, cnt in results)
            writer.writerow(["TOTAL", total])
        print(f"CSV 저장: {args.output}")


if __name__ == "__main__":
    main()
