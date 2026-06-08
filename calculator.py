"""Calculate OT hours from parsed attendance data."""
from datetime import time, timedelta, datetime

WORK_START = time(8, 30)
WORK_END = time(16, 30)
OT_MAX = time(20, 30)   # OT นับได้สูงสุดถึง 20:30
RATE_WEEKDAY = 50       # บาท/ชม
RATE_HOLIDAY = 60       # บาท/ชม


def time_to_minutes(t):
    return t.hour * 60 + t.minute


def minutes_to_hours_floor(minutes):
    return minutes // 60


def calculate_ot(days):
    """
    Process list of day dicts, return list with added OT fields:
      - ot_weekday: hours (int) at 50/hr — OT หลัง 16:30 สูงสุดถึง 20:30
      - ot_holiday: hours (int) at 60/hr — ชม. ที่ทำงานใน 08:30-16:30
      - time_out_str: departure time string for weekday OT days
    """
    work_start_min = time_to_minutes(WORK_START)
    work_end_min = time_to_minutes(WORK_END)
    ot_max_min = time_to_minutes(OT_MAX)
    result = []

    for d in days:
        day = dict(d)
        day["ot_weekday"] = 0
        day["ot_holiday"] = 0
        day["time_out_str"] = ""
        day["holiday_time_in_str"] = ""
        day["holiday_time_out_str"] = ""

        time_in = d.get("time_in")
        time_out = d.get("time_out")
        note = d.get("note", "")

        if time_in is None or time_out is None:
            result.append(day)
            continue

        is_holiday_work = "วันหยุดราชการ" in note

        if is_holiday_work:
            # วันหยุดที่มาทำงาน: นับ 08:30-12:00 และ 13:00-16:30 (หักพักเที่ยง)
            in_min = time_to_minutes(time_in)
            out_min = time_to_minutes(time_out)
            noon_start = 12 * 60
            noon_end = 13 * 60
            morning = max(0, min(out_min, noon_start) - max(in_min, work_start_min))
            afternoon = max(0, min(out_min, work_end_min) - max(in_min, noon_end))
            total_min = morning + afternoon
            if total_min > 0:
                day["ot_holiday"] = minutes_to_hours_floor(total_min)
                # คำนวณเวลาแสดงในช่องเวลากลับ/เวลามา
                if morning > 0 and afternoon == 0:
                    # ทำงานเฉพาะเช้า
                    session_start = work_start_min
                elif afternoon > 0:
                    # ทำงานช่วงบ่าย (หรือทั้งเช้า+บ่าย นับบ่ายเป็นหลัก)
                    session_start = noon_end
                h_in, m_in = divmod(session_start, 60)
                day["holiday_time_in_str"] = f"{h_in:02d}.{m_in:02d}"
                # เวลาออก = เริ่ม session + ชม. OT ที่นับได้
                session_end = session_start + day["ot_holiday"] * 60
                h_out, m_out = divmod(session_end, 60)
                day["holiday_time_out_str"] = f"{h_out:02d}.{m_out:02d}"
        else:
            # วันทำงานปกติ: OT หลัง 16:30 สูงสุดถึง 20:30
            out_min = time_to_minutes(time_out)
            if out_min > work_end_min:
                effective_out = min(out_min, ot_max_min)
                ot_min = effective_out - work_end_min
                day["ot_weekday"] = minutes_to_hours_floor(ot_min)
                if day["ot_weekday"] > 0:
                    # แสดงเวลากลับ = 16:30 + จำนวนชั่วโมง OT ที่นับได้
                    display_min = work_end_min + day["ot_weekday"] * 60
                    h, m = divmod(display_min, 60)
                    day["time_out_str"] = f"{h:02d}.{m:02d}"

        result.append(day)

    return result


def summarize(days_with_ot):
    total_weekday_hrs = sum(d["ot_weekday"] for d in days_with_ot)
    total_holiday_hrs = sum(d["ot_holiday"] for d in days_with_ot)
    amount_weekday = total_weekday_hrs * RATE_WEEKDAY
    amount_holiday = total_holiday_hrs * RATE_HOLIDAY
    total_amount = amount_weekday + amount_holiday
    return {
        "weekday_hours": total_weekday_hrs,
        "holiday_hours": total_holiday_hrs,
        "weekday_amount": amount_weekday,
        "holiday_amount": amount_holiday,
        "total_amount": total_amount,
    }
