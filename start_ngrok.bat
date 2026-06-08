@echo off
echo Starting ngrok tunnel for OT System...
cd /d D:\OT\ot_system
ngrok.exe http 5000
pause
