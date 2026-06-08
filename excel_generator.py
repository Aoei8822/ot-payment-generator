"""Generate OT payment Excel (ใบขวาง) from attendance data."""
import os
import re
import shutil
import openpyxl
from openpyxl import load_workbook
from openpyxl.cell import MergedCell
from openpyxl.styles import PatternFill
from calculator import RATE_WEEKDAY, RATE_HOLIDAY

THAI_MONTHS = {
    1: "มกราคม", 2: "กุมภาพันธ์", 3: "มีนาคม", 4: "เมษายน",
    5: "พฤษภาคม", 6: "มิถุนายน", 7: "กรกฎาคม", 8: "สิงหาคม",
    9: "กันยายน", 10: "ตุลาคม", 11: "พฤศจิกายน", 12: "ธันวาคม",
}

TEMPLATE_PATH = os.path.join(os.path.dirname(__file__), "template.xlsx")
DAY_COL_OFFSET = 3  # day 1 = col D = col 4

FILL_WHITE  = PatternFill("solid", fgColor="FFFFFF")   # วันปกติมี OT
FILL_GRAY   = PatternFill("solid", fgColor="C0C0C0")   # วันปกติไม่มี OT
FILL_HOLIDAY = PatternFill("solid", fgColor="EAEAEA")  # วันหยุด (มีหรือไม่มี OT)


def day_to_col(day):
    return DAY_COL_OFFSET + day


def set_cell(ws, row, col, value=None, fill=None):
    """Write to top-left cell only (skip MergedCell)."""
    for (r, c), cell in ws._cells.items():
        if r == row and c == col and not isinstance(cell, MergedCell):
            if value is not None:
                cell.value = value
            if fill is not None:
                cell.fill = fill
            return
    # Cell doesn't exist yet (not in template), create it
    cell = ws.cell(row=row, column=col)
    if not isinstance(cell, MergedCell):
        if value is not None:
            cell.value = value
        if fill is not None:
            cell.fill = fill


def apply_col_fill(ws, col, fill, rows=range(4, 21)):
    """Apply fill to all non-merged cells in a column."""
    for row in rows:
        for (r, c), cell in ws._cells.items():
            if r == row and c == col and not isinstance(cell, MergedCell):
                cell.fill = fill


def generate_excel(parsed, days_with_ot, output_path):
    shutil.copy2(TEMPLATE_PATH, output_path)
    wb = load_workbook(output_path)
    ws = wb.active

    month = parsed["month"]
    year = parsed["year"]
    month_name = THAI_MONTHS.get(month, "")

    # Update row 2 header
    cell2 = ws.cell(row=2, column=1)
    if cell2.value and isinstance(cell2.value, str):
        new_val = re.sub(
            r"ประจำเดือน\s+\S+\s+\d+",
            f"ประจำเดือน  {month_name}  {year}",
            cell2.value
        )
        cell2.value = new_val

    # Clear rows 7-20, cols 4-34
    for (r, c), cell in list(ws._cells.items()):
        if 7 <= r <= 20 and 4 <= c <= 34:
            if not isinstance(cell, MergedCell):
                cell.value = None

    # Build lookup: day → day data
    day_map = {d["day"]: d for d in days_with_ot}

    # Apply colors and fill data for each day 1-31
    for day in range(1, 32):
        col = day_to_col(day)
        if col < 4 or col > 34:
            continue

        d = day_map.get(day)
        note = d.get("note", "") if d else ""
        has_time = (d and d.get("time_in") is not None) if d else False
        is_holiday = "วันหยุดราชการ" in note

        if is_holiday:
            fill = FILL_HOLIDAY
        elif d and d.get("ot_weekday", 0) > 0:
            fill = FILL_WHITE
        else:
            fill = FILL_GRAY

        apply_col_fill(ws, col, fill)

        if not d:
            continue

        # Weekday OT
        if d.get("ot_weekday", 0) > 0:
            ws.cell(row=7, column=col).value = d["ot_weekday"]
            if d.get("time_out_str"):
                ws.cell(row=9, column=col).value = d["time_out_str"]
                ws.cell(row=17, column=col).value = "16.30"

        # Holiday OT
        if d.get("ot_holiday", 0) > 0:
            ws.cell(row=8, column=col).value = d["ot_holiday"]
            if d.get("holiday_time_out_str"):
                ws.cell(row=9, column=col).value = d["holiday_time_out_str"]
            if d.get("holiday_time_in_str"):
                ws.cell(row=17, column=col).value = d["holiday_time_in_str"]

    wb.save(output_path)
    return output_path
