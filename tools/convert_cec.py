"""Convert one CEC county mayor worksheet from all.zip to UTF-8 CSV."""
import argparse
import csv
import re
from pathlib import Path
from zipfile import ZipFile

import xlrd


def vote_count(cell):
    if isinstance(cell, float) and cell.is_integer():
        return int(cell)
    text = str(cell).strip().replace(",", "")
    if not re.fullmatch(r"[0-9]+", text):
        raise ValueError(f"無效票數：{cell!r}")
    return int(text)


def convert(archive, county, output):
    with ZipFile(archive) as source:
        matches = [
            item for item in source.infolist()
            if re.fullmatch(rf"縣表3-1-[0-9]+\({re.escape(county)}\)-.+\.xls", Path(item.filename).name)
        ]
        if len(matches) != 1 or matches[0].file_size > 10 * 1024 * 1024:
            raise ValueError(f"找不到唯一且大小合適的 {county} 縣市長工作表。")
        workbook = xlrd.open_workbook(file_contents=source.read(matches[0]), on_demand=True)
    sheet = workbook.sheet_by_index(0)
    if sheet.row_values(1)[:3] != ["行政區別", "村里別", "投開票所別"]:
        raise ValueError("不支援此工作表欄位格式。")
    valid_column = next(column for column in range(3, sheet.ncols)
                        if "有效票數" in str(sheet.cell_value(1, column)))
    names = [str(sheet.cell_value(2, column)).splitlines()[1].strip()
             for column in range(3, valid_column)]
    if len(set(names)) != len(names) or len(names) < 2 or not all(names):
        raise ValueError("候選人欄名不完整或重複。")
    district = ""
    precincts = set()
    records = []
    for row_index in range(3, sheet.nrows):
        row = sheet.row_values(row_index)
        current = str(row[0]).strip()
        if current:
            district = current
        if row[2] in ("", None):
            continue
        precinct = str(vote_count(row[2]))
        key = district, precinct
        if not district or key in precincts:
            raise ValueError(f"行政區或投開票所編號有誤：{key}")
        counts = [vote_count(cell) for cell in row[3:valid_column]]
        if sum(counts) != vote_count(row[valid_column]):
            raise ValueError(f"候選人合計與有效票數不同：{key}")
        precincts.add(key)
        records.extend((district, precinct, name, votes)
                       for name, votes in zip(names, counts, strict=True))
    if not records:
        raise ValueError("找不到投開票所資料列。")
    with open(output, "x", encoding="utf-8-sig", newline="") as target:
        writer = csv.writer(target)
        writer.writerow(["district", "precinct", "candidate", "votes"])
        writer.writerows(records)
    print(f"{county}：{len(precincts)} 所、{len(names)} 位候選人。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    parser.add_argument("county")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    convert(args.archive, args.county, args.output)
