@echo off
chcp 65001 >nul
echo =======================================
echo 	    ✦ UnChatting
echo =======================================
echo                v0.36
echo          created by: SpVlone
echo.

echo [+] Запускается сервер...
timeout /t 2 /nobreak >nul
echo [+] Убирается цензура с ИИ...
timeout /t 5 /nobreak >nul
python UnChatting_Server.py
