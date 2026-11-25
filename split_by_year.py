# python split_by_year.py [입력폴더]
# 입력폴더(기본 D:\tmpData\2023)의 각 csv 를 '기준연도' 값(2019~2022) 별로 나눠
# 입력폴더\{연도}\{지역}_개별공시지가정보_{연도}.csv 로 저장한다. (원본 인코딩 CP949 그대로 유지)
import csv
import io
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

SRC_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(r"D:\tmpData\2023")
YEARS = ["2019", "2020", "2021", "2022"]
YEAR_COL = "기준연도"
ENCODING = "cp949"
BUF = 16 * 1024 * 1024
WORKERS = 3


# 파일명의 마지막 '_' 뒤(날짜)를 연도로 바꾼 출력 파일명을 만든다
def out_name(src: Path, year: str) -> str:
    stem = src.stem.rsplit("_", 1)[0]
    return f"{stem}_{year}.csv"


# 한 줄(bytes)에서 연도 컬럼 값을 꺼낸다. 따옴표가 있으면 csv 파서로, 없으면 단순 split
def get_year(line: bytes, idx: int) -> bytes | None:
    if b'"' in line:
        row = next(csv.reader(io.StringIO(line.decode(ENCODING, errors="replace"))), [])
        return row[idx].strip().encode() if len(row) > idx else None
    parts = line.split(b",", idx + 1)
    return parts[idx].strip() if len(parts) > idx else None


# csv 한 개를 스트리밍으로 읽어 연도별 파일에 나눠 쓴다
def split_file(src: Path) -> str:
    year_bytes = {y.encode(): y for y in YEARS}
    counts = {y: 0 for y in YEARS}
    skipped = 0
    with open(src, "rb", buffering=BUF) as f:
        header = f.readline()
        cols = header.decode(ENCODING).strip().split(",")
        idx = cols.index(YEAR_COL)

        outs = {}
        for y in YEARS:
            d = SRC_DIR / y
            d.mkdir(exist_ok=True)
            o = open(d / out_name(src, y), "wb", buffering=BUF)
            o.write(header)
            outs[y.encode()] = o
        try:
            for line in f:
                yb = get_year(line, idx)
                o = outs.get(yb)
                if o is None:
                    skipped += 1
                    continue
                o.write(line)
                counts[year_bytes[yb]] += 1
        finally:
            for o in outs.values():
                o.close()
    return f"{src.name}: " + ", ".join(f"{y}={c:,}" for y, c in counts.items()) + f", 기타연도={skipped:,}"


def main():
    files = sorted(SRC_DIR.glob("*.csv"))
    print(f"{len(files)}개 파일 처리 시작", flush=True)
    with ProcessPoolExecutor(max_workers=WORKERS) as ex:
        for msg in ex.map(split_file, files):
            print(msg, flush=True)
    print("완료")


if __name__ == "__main__":
    main()
