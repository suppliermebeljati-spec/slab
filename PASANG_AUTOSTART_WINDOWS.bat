@echo off
cd /d "%~dp0"
title PASANG AUTOSTART WINDOWS - SUAR SLAB SULTAN FURNITURE
echo Memasang Task Scheduler Windows agar Suar Slab Auto-Sync 24 Jam jalan otomatis saat PC menyala...
schtasks /create /tn "SuarSlab_AutoSync_24Jam" /tr "\"%%~dp0MULAI_AUTO_24JAM.bat\"" /sc onlogon /rl highest /f
echo.
echo Selesai! Cek di Task Scheduler Windows: SuarSlab_AutoSync_24Jam
pause
