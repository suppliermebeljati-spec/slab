@echo off
cd /d "%~dp0"
title "AUTO-SYNC 24 JAM v4.0 - GOOGLE SHOPPING & IMAGES SEO (SUAR SLAB)"
echo ============================================================
echo   AUTO-SYNC 24 JAM v4.0 - SUAR SLAB SULTAN FURNITURE
echo   Google Shopping Feed + Editorial 6-Image SEO + GitHub AI
echo ============================================================
echo.
python prepare_hd_images.py --images-dir images --width 1200 --height 800
python generate_merchant_feed.py
python sync_24jam.py --profile suarslab --daily-target 15 --start-hour 0 --end-hour 24 --sync-interval 60
echo.
pause
