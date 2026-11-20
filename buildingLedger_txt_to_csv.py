# python buildingLedger_txt_to_csv.py : 전체를 변환
# python buildingLedger_txt_to_csv.py 표제부 : 접두어를 붙이면 그 파일만 변환

import csv
import sys
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"
OUT_DIR = DATA_DIR / "csv"

# 데이터 파일명 접두어 -> 컬럼명 파일
TARGETS = {
    "총괄표제부": "총괄표제부 컬럼명.txt",
    "표제부": "표제부 컬럼명.txt",
    "폐쇄말소_총괄표제부": "폐쇄말소_총괄표제부 컬럼명.txt",
    "폐쇄말소_표제부": "폐쇄말소_표제부 컬럼명.txt",
}


# 컬럼명 파일에서 컬럼명만 추출 (탭 뒤의 데이터 타입은 무시)
def load_columns(path: Path) -> list[str]:
    columns = []
    with open(path, encoding="utf-8-sig") as f:
        for line in f:
            name = line.split("\t")[0].strip()
            if name:
                columns.append(name)
    return columns


# '|' 구분 txt 파일을 한 줄씩 읽어 csv로 변환 (대용량 대응)
# 컬럼 수가 맞지 않는 행은 건너뛰지 않고 그대로 쓰되, 개수를 집계해 출력한다
def convert(txt_path: Path, columns: list[str], out_path: Path) -> None:
    n_cols = len(columns)
    total = 0
    mismatch = 0
    mismatch_samples = []

    with open(txt_path, encoding="utf-8", errors="replace", newline="") as fin, \
            open(out_path, "w", encoding="utf-8-sig", newline="") as fout:
        writer = csv.writer(fout)
        writer.writerow(columns)
        for line in fin:
            line = line.rstrip("\r\n")
            if not line:
                continue
            fields = line.split("|")
            # 행 끝에 구분자가 하나 더 붙어 컬럼 수가 1개 많은 경우 마지막 빈 값 제거
            if len(fields) == n_cols + 1 and fields[-1] == "":
                fields.pop()
            if len(fields) != n_cols:
                mismatch += 1
                if len(mismatch_samples) < 5:
                    mismatch_samples.append((total + 1, len(fields)))
            writer.writerow(fields)
            total += 1
            if total % 1_000_000 == 0:
                print(f"  {total:,} rows...", flush=True)

    print(f"  완료: {total:,} rows, 컬럼수 불일치 {mismatch:,} rows")
    for row_no, cnt in mismatch_samples:
        print(f"    - {row_no}번째 행: 필드 {cnt}개 (기대 {n_cols}개)")


def main() -> None:
    OUT_DIR.mkdir(exist_ok=True)
    # 인자로 접두어를 주면 해당 파일만 변환
    selected = sys.argv[1:] or list(TARGETS)
    for prefix in selected:
        columns = load_columns(DATA_DIR / TARGETS[prefix])
        for txt_path in sorted(DATA_DIR.glob(f"{prefix}_*.txt")):
            # '표제부_*' 패턴이 다른 접두어 파일과 겹치지 않도록 확인
            if not txt_path.stem.startswith(prefix + "_") or txt_path.stem[len(prefix) + 1:][:1] not in "0123456789":
                continue
            out_path = OUT_DIR / f"{txt_path.stem}.csv"
            print(f"{txt_path.name} -> {out_path.name} ({len(columns)} columns)")
            convert(txt_path, columns, out_path)


if __name__ == "__main__":
    main()
