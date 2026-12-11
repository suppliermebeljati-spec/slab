@echo off
cd /d "%~dp0"
title OPTIMASI GAMBAR 1200x800 HD WEBP - SUAR SLAB
python prepare_hd_images.py --images-dir images --width 1200 --height 800 --quality 88
pause
