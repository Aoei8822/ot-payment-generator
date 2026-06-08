# ระบบสร้างใบขวาง OT อัตโนมัติ

แปลงรายงานการลงเวลา PDF (HR_RP_003_TimeToWork) เป็นใบขวาง Excel โดยอัตโนมัติ

## กฎการคำนวณ OT

| ประเภท | เวลา | อัตรา |
|--------|------|-------|
| วันทำงานปกติ | OT หลัง 16:30 ถึง 20:30 (ปัดเศษลง) | 50 บาท/ชม. |
| วันหยุดราชการ | 08:30-12:00 และ 13:00-16:30 (ปัดเศษลง) | 60 บาท/ชม. |

## การติดตั้ง

```bash
pip install flask pdfplumber openpyxl
```

## การใช้งาน

1. วาง `template.xlsx` (ใบขวาง template) ไว้ในโฟลเดอร์นี้
2. รัน Flask:
```bash
python app.py
```
3. เปิดเบราว์เซอร์ที่ `http://localhost:5000`
4. อัปโหลด PDF รายงานลงเวลา → ดาวน์โหลด Excel

## แชร์ให้คนอื่นใช้ด้วย ngrok

```bash
ngrok http 5000
```

## โครงสร้างไฟล์

```
ot_system/
├── app.py              # Flask web app
├── parser.py           # อ่านข้อมูลจาก PDF
├── calculator.py       # คำนวณ OT
├── excel_generator.py  # สร้างไฟล์ Excel
├── template.xlsx       # ใบขวาง template (ไม่ได้รวมใน repo)
└── templates/
    └── index.html      # หน้าเว็บ
```

## หมายเหตุ

- ระบบไม่เก็บประวัติผู้ใช้
- ไฟล์ PDF ถูกลบทันทีหลังประมวลผล
