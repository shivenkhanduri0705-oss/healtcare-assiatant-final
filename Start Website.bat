@echo off
title AI Healthcare Assistant - Website Launcher
echo.
echo ========================================
echo    🏥 AI Healthcare Assistant
echo    Website & QR Code Launcher
echo ========================================
echo.

echo 📱 Generating QR Codes...
python generate_qr.py
echo.

echo 🌐 Opening Website...
start index.html
echo.

echo 🚀 Launching Streamlit App...
cd ..
streamlit run app.py
echo.

echo.
echo ========================================
echo    🎉 All Systems Launched!
echo    📱 Scan QR codes for mobile access
echo    🌐 Website: Open in browser
echo    🖥️  Streamlit: http://localhost:8501
echo ========================================
echo.
pause
