"""Parse PDF attendance report from HR_RP_003_TimeToWork format."""
import re
import pdfplumber
from datetime import time


THAI_MONTHS = {
    "มกราคม": 1, "กุมภาพันธ์": 2, "มีนาคม": 3, "เมษายน": 4,
    "พฤษภาคม": 5, "มิถุนายน": 6, "กรกฎาคม": 7, "สิงหาคม": 8,
    "กันยายน": 9, "ตุลาคม": 10, "พฤศจิกายน": 11, "ธันวาคม": 12,
}
THAI_MONTHS_REV = {v: k for k, v in THAI_MONTHS.items()}


def parse_time(t_str):
    """Parse time string like '07:32 น.' -> time object."""
    if not t_str:
        return None
    m = re.search(r"(\d{1,2}):(\d{2})", t_str)
    if m:
        return time(int(m.group(1)), int(m.group(2)))
    return None


def parse_pdf(pdf_path):
    """
    Returns dict with:
      - employee_name: str
      - position: str
      - department: str
      - month: int
      - year: int (Thai year)
      - days: list of dicts {day, time_in, time_out, total_hours, status, note}
    """
    result = {
        "employee_name": "",
        "position": "",
        "department": "",
        "month": 0,
        "year": 0,
        "days": [],
    }

    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            text = page.extract_text() or ""
            lines = [l.strip() for l in text.split("\n") if l.strip()]

            for line in lines:
                # Employee info line: "นางสาวธีรชญาน์ และมาน นักวิชาการคอมพิวเตอร์ ระดับชำนาญการ กรมทรัพย์สินทางปัญญา"
                if not result["employee_name"]:
                    for dept_keyword in ["กรม", "สำนัก", "กอง"]:
                        if dept_keyword in line and ("นาย" in line or "นาง" in line or "นางสาว" in line):
                            # Try to extract department
                            dept_match = re.search(r"(กรม\S+|สำนัก\S+)", line)
                            if dept_match:
                                result["department"] = dept_match.group(1)
                            # Extract name (first token that starts with title)
                            name_match = re.match(r"^(นาย|นาง(?:สาว)?)\S+(?:\s+\S+)?", line)
                            if name_match:
                                result["employee_name"] = name_match.group(0)

                # Period line: "วันที่ 1 พฤษภาคม 2569 - 31 พฤษภาคม 2569"
                period_match = re.search(r"วันที่\s+\d+\s+(\S+)\s+(\d+)\s*-", line)
                if period_match:
                    month_name = period_match.group(1)
                    year = int(period_match.group(2))
                    if month_name in THAI_MONTHS:
                        result["month"] = THAI_MONTHS[month_name]
                        result["year"] = year

            # Extract table
            tables = page.extract_tables()
            for table in tables:
                for row in table:
                    if not row or not row[0]:
                        continue
                    # Row format: [day_str, time_in, time_out, total_hours, late_flag, note]
                    day_str = str(row[0]).strip()
                    day_match = re.match(r"^(\d+)", day_str)
                    if not day_match:
                        continue
                    day_num = int(day_match.group(1))

                    # Flatten row - some PDFs may have different column counts
                    cols = [str(c).strip() if c else "" for c in row]

                    time_in_str = cols[1] if len(cols) > 1 else ""
                    time_out_str = cols[2] if len(cols) > 2 else ""
                    total_str = cols[3] if len(cols) > 3 else ""
                    note = cols[-1] if len(cols) > 0 else ""

                    # If note contains holiday marker in time fields, adjust
                    if "วันหยุด" in time_in_str:
                        note = time_in_str
                        time_in_str = ""
                        time_out_str = ""

                    time_in = parse_time(time_in_str)
                    time_out = parse_time(time_out_str)

                    result["days"].append({
                        "day": day_num,
                        "time_in": time_in,
                        "time_out": time_out,
                        "total_str": total_str,
                        "note": note,
                    })

    # If table extraction missed rows, try text-based parsing
    if not result["days"]:
        result["days"] = _parse_text_fallback(pdf_path)

    # Deduplicate and sort
    seen = set()
    unique_days = []
    for d in result["days"]:
        if d["day"] not in seen:
            seen.add(d["day"])
            unique_days.append(d)
    result["days"] = sorted(unique_days, key=lambda x: x["day"])

    return result


def _parse_text_fallback(pdf_path):
    """Fallback: parse from raw text lines."""
    days = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            text = page.extract_text() or ""
            lines = text.split("\n")
            for line in lines:
                line = line.strip()
                # Pattern: "8 พฤษภาคม 2569 07:22 น. 20:31 น. 13:09 ชม. ปกติ"
                m = re.match(
                    r"^(\d+)\s+\S+\s+\d+\s+"
                    r"(\d{1,2}:\d{2}\s*น\.)?\s*"
                    r"(\d{1,2}:\d{2}\s*น\.)?\s*"
                    r"([\d:]+\s*ชม\.?)?\s*"
                    r"(.*)$",
                    line,
                )
                if m:
                    day_num = int(m.group(1))
                    time_in = parse_time(m.group(2) or "")
                    time_out = parse_time(m.group(3) or "")
                    note = (m.group(5) or "").strip()
                    days.append({
                        "day": day_num,
                        "time_in": time_in,
                        "time_out": time_out,
                        "total_str": m.group(4) or "",
                        "note": note,
                    })
                # Pattern: "8 พฤษภาคม 2569 วันหยุดราชการ"
                elif re.match(r"^\d+\s+\S+\s+\d+\s+วันหยุดราชการ$", line):
                    m2 = re.match(r"^(\d+)", line)
                    if m2:
                        days.append({
                            "day": int(m2.group(1)),
                            "time_in": None,
                            "time_out": None,
                            "total_str": "",
                            "note": "วันหยุดราชการ",
                        })
    return days
