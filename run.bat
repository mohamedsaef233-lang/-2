@echo off
chcp 65001
title نظام شهداء الكرامة - الشونة
echo ========================================
echo    نظام استخراج البيانات من أجلال
echo    مدرسة شهداء الكرامة - الشونة
echo ========================================
echo.
echo 📦 جاري تثبيت المتطلبات...
pip install -r requirements.txt
echo.
echo 🚀 جاري تشغيل التطبيق...
echo 🌐 سيفتح المتصفح تلقائياً على:
echo    http://localhost:5000
echo.
echo ⏳ يرجى الانتظار...
timeout /t 5 /nobreak >nul
start http://localhost:5000
python app.py
pause