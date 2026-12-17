@echo off
cd /d "%~dp0"
title "SELENIUM AUTO UPLOAD v4.0 - GOOGLE SHOPPING & IMAGES SEO"
echo ============================================================
echo   Suar Slab Sultan Furniture v4.0 - Upload Blogger Selenium
echo   Editorial 6-H2 Image Layout + Schema Product Google Shopping
echo ============================================================
echo.
python prepare_hd_images.py --images-dir images --width 1200 --height 800
git pull --rebase --autostash origin main
python blogger_selenium_auto_upload.py --plan products_plan_ai.json --profile suarslab --group-size 6 --limit 10
python generate_merchant_feed.py
echo.
pause
