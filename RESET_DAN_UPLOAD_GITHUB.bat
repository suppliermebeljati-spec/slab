@echo off
cd /d "%~dp0"
title "UPLOAD DATA & GAMBAR KE GITHUB (TANPA SELENIUM)"
echo ============================================================
echo   PUSH GAMBAR ^& PENGOLAH DATA AI KE GITHUB:
echo   https://github.com/suppliermebeljati-spec/slab
echo ============================================================
echo.
if not exist .git (
    git init
    git branch -M main
)
git config user.name "suppliermebeljati-spec"
git config user.email "suppliermebeljati@gmail.com"
git remote remove origin >nul 2>nul
git remote add origin https://github.com/suppliermebeljati-spec/slab.git

git add .gitignore .github/ local_vision_analyzer.py prepare_hd_images.py generate_merchant_feed.py requirements.txt README.md images/ posted_manifest.json products_plan_ai.json katalog_ai.csv ai_vision_cache.json sku_registry.json google_shopping_feed.xml
git commit -m "seo(v4.2): update Suar Slab Furniture Supplier AI & Raw Slab/Suar Slab labels"
git pull --rebase --autostash origin main
git push -u origin main
echo.
echo [SELESAI] Hanya gambar ^& program pengolah data yang masuk ke GitHub.
pause
