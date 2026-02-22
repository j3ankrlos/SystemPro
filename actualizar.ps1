# ============================================================
#  actualizar.ps1  -  Control de versiones SystemPro
#  Uso:  .\actualizar.ps1 [-Mensaje "descripcion del cambio"]
# ============================================================

param(
    [string]$Mensaje = ""
)

$Repo = "c:\Users\jean.gonzalez\Desktop\Medicina Sitio1\Access\SystemSit1"
Set-Location $Repo

Write-Host ""
Write-Host "=======================================" -ForegroundColor Cyan
Write-Host "   CONTROL DE VERSIONES - SystemPro   " -ForegroundColor Cyan
Write-Host "=======================================" -ForegroundColor Cyan
Write-Host ""

# --- 1. Verificar estado ---
$status = git status --porcelain
if (-not $status) {
    Write-Host "[OK] No hay cambios pendientes. El repositorio está al día." -ForegroundColor Green
    exit 0
}

Write-Host "[INFO] Archivos modificados:" -ForegroundColor Yellow
git status --short
Write-Host ""

# --- 2. Agregar todos los cambios ---
git add -A
Write-Host "[OK] Cambios agregados al stage." -ForegroundColor Green

# --- 3. Generar mensaje de commit ---
$Fecha = Get-Date -Format "yyyy-MM-dd HH:mm"
if ($Mensaje -eq "") {
    $Mensaje = "Actualizacion sistema: $Fecha"
}

$CommitMsg = "$Mensaje [$Fecha]"

# --- 4. Commit ---
git commit -m $CommitMsg
Write-Host ""
Write-Host "[OK] Commit realizado: $CommitMsg" -ForegroundColor Green

# --- 5. Push a GitHub ---
Write-Host ""
Write-Host "[INFO] Subiendo cambios a GitHub..." -ForegroundColor Yellow
git push origin main

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "=======================================" -ForegroundColor Green
    Write-Host "[EXITO] Repositorio actualizado en GitHub." -ForegroundColor Green
    Write-Host "=======================================" -ForegroundColor Green
} else {
    Write-Host ""
    Write-Host "[ERROR] No se pudo subir a GitHub. Verifica tu conexion o credenciales." -ForegroundColor Red
    Write-Host "        Puedes intentar manualmente: git push origin main" -ForegroundColor Red
}

Write-Host ""
