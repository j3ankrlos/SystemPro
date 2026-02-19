@echo off
setlocal
title Granja System - Portabilidad

echo ======================================================
echo           SISTEMA DE GESTION - GRANJA
echo              Iniciando aplicacion...
echo ======================================================
echo.

:: 1. Verificar si Python esta instalado
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python no se encuentra instalado en este equipo.
    echo Por favor, instale Python desde python.org para continuar.
    pause
    exit /b
)

:: 2. Crear entorno virtual si no existe
if not exist "venv\" (
    echo [+] Creando entorno virtual local por primera vez...
    python -m venv venv
    if %errorlevel% neq 0 (
        echo [ERROR] No se pudo crear el entorno virtual.
    )
)

:: 3. Activar el entorno virtual
echo [+] Activando entorno...
call venv\Scripts\activate

:: 4. Instalar dependencias
echo [+] Verificando dependencias (requiere internet la primera vez)...
pip install -r requirements.txt --quiet

if %errorlevel% neq 0 (
    echo.
    echo [ERROR] No se pudieron instalar las dependencias. 
    echo Verifique su conexion a internet e intente de nuevo.
    pause
    exit /b
)

:: 5. Ejecutar migraciones (por si acaso)
echo [+] Verificando base de datos...
python manage.py migrate --noinput

:: 6. Abrir navegador y ejecutar servidor
echo.
echo ======================================================
echo        SISTEMA LISTO EN: http://127.0.0.1:8000
echo ======================================================
echo.

:: Lanzar un proceso paralelo que espera 5 segundos y abre el navegador
start /b cmd /c "timeout /t 5 /nobreak >nul && start http://127.0.0.1:8000"

echo [INFO] El servidor se cerrara solo cuando cierre el navegador.
echo [INFO] Monitoreando actividad...
python manage.py runserver --noreload > "server_log.txt" 2>&1
