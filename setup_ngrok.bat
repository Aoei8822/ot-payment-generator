@echo off
echo ========================================
echo   ตั้งค่า ngrok Authtoken
echo ========================================
echo.
echo 1. ไปที่ https://dashboard.ngrok.com/get-started/your-authtoken
echo 2. ลอกอิน (หรือสมัครฟรี)
echo 3. คัดลอก authtoken
echo.
set /p TOKEN="วางหรือพิมพ์ authtoken ที่นี่: "
cd /d D:\OT\ot_system
ngrok.exe config add-authtoken %TOKEN%
echo.
echo ตั้งค่าสำเร็จ! ตอนนี้รัน start_ngrok.bat ได้เลย
pause
