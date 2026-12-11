@echo off
cd /d "%~dp0"
title RESET DAN UPLOAD GITHUB - SUAR SLAB (suppliermebeljati-spec/slab)
echo ============================================================
echo   UPLOAD / SYNC KE GITHUB:
echo   https://github.com/suppliermebeljati-spec/slab
echo ============================================================
echo.
if not exist .git (
    echo [INIT] Menginisialisasi repositori Git baru...
    git init
)
git remote remove origin >nul 2>nul
git remote add origin https://github.com/suppliermebeljati-spec/slab.git
git checkout --orphan clean-suarslab-main
git add -A
git commit -m "init: Suar Slab Furniture Supplier Auto-Blogger (https://suarslab.furnituresultan.com/)"
git branch -D main >nul 2>nul
git branch -m main
git push -u -f origin main
echo.
echo [SELESAI] Repositori berhasil di-push ke https://github.com/suppliermebeljati-spec/slab
pause
