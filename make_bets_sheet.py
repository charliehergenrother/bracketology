#!/usr/bin/env python3
"""Turn the Monte Carlo CSV into a spreadsheet with the "Expected return" column shaded.

Usage: ./make_bets_sheet.py [input.csv] [output.xlsx]
"""
import csv
import os
import sys
import zipfile

from openpyxl import Workbook
from openpyxl.formatting.rule import ColorScaleRule

INPUT = "excelPath/montecarlooutput2027.csv"
OUTPUT = "excelPath/good_bets.xlsx"

# CSV section title -> spreadsheet tab. Sections not listed here are skipped.
SECTIONS = {
    "WIN CONFERENCE": "win conference",
    "MAKE TOURNAMENT": None,
    "MAKE TOURNAMENT - YES": "make tournament",
    "MAKE TOURNAMENT - NO": "make tournament",
    "FINAL FOURS": "final four",
    "NATIONAL CHAMPIONS": "natties",
}
WIDTHS = [20, 8, 8, 8, 9, 8, 8, 8, 9, 8, 8, 8, 10, 16, 13]


def to_number(text):
    try:
        number = float(text)
    except ValueError:
        return text if text else None
    return int(number) if number.is_integer() else number


def fix_timestamps(path):
    """Some openpyxl builds write dates ending in "+00:00Z", which Excel rejects."""
    temp = path + ".tmp"
    with zipfile.ZipFile(path) as old, zipfile.ZipFile(temp, "w", zipfile.ZIP_DEFLATED) as new:
        for item in old.infolist():
            data = old.read(item.filename)
            if item.filename == "docProps/core.xml":
                data = data.replace(b"+00:00Z<", b"Z<")
            new.writestr(item, data)
    os.replace(temp, path)


def main():
    source = sys.argv[1] if len(sys.argv) > 1 else INPUT
    target = sys.argv[2] if len(sys.argv) > 2 else OUTPUT

    book = Workbook()
    book.remove(book.active)
    sheets = {}
    for name in ["win conference", "make tournament", "final four", "natties"]:
        sheet = sheets[name] = book.create_sheet(name)
        for index, width in enumerate(WIDTHS):
            sheet.column_dimensions[chr(ord("A") + index)].width = width
        sheet.conditional_formatting.add("N1:N1048576", ColorScaleRule(
            start_type="min", start_color="FCFCFF", end_type="max", end_color="63BE7B"))

    current = None
    with open(source, newline="") as f:
        for row in csv.reader(f):
            if len(row) == 1 and row[0] in SECTIONS:
                current = sheets.get(SECTIONS[row[0]])
                if row[0].startswith("MAKE TOURNAMENT -") and current is not None:
                    if current.max_row > 1:
                        current.append([])
                    current.append([row[0]])
                continue
            if current is not None:
                current.append([to_number(cell) for cell in row])
                current.cell(current.max_row, 14).number_format = "0%"    # column N: expected return
                current.cell(current.max_row, 2).number_format = "[<100]0.00;0"    # column B: decimals only under +100

    for name in ["final four", "natties"]:
        sheets[name].freeze_panes = "B2"

    try:
        book.save(target)
        fix_timestamps(target)
    except PermissionError:
        sys.exit("Couldn't save " + target + ". Is it open in Excel? Close it and run this again.")
    print("Wrote", target)


if __name__ == "__main__":
    main()

