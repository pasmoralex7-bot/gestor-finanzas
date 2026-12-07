@echo off
REM Enciende el Gestor de finanzas y lo abre en el navegador.
REM Se usa con doble clic (o desde el acceso directo del escritorio).
REM Para apagar la app: cerrar esta ventana.
title Gestor de finanzas
cd /d "%~dp0"

REM Si la app ya esta encendida (puerto 5000 en uso), solo abre el navegador.
netstat -ano | findstr /r /c:":5000 .*LISTENING" >nul
if %errorlevel%==0 (
    start "" http://127.0.0.1:5000
    exit /b
)

echo Gestor de finanzas encendido en http://127.0.0.1:5000
echo No cierres esta ventana mientras uses la app. Para apagarla, cierrala.
echo.

REM Abre el navegador 3 segundos despues, cuando la app ya este lista.
start "" /min cmd /c "timeout /t 3 /nobreak >nul & start http://127.0.0.1:5000"
uv run flask --app app run
pause
