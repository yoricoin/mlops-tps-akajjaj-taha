# Script de demarrage des serveurs Web MLOps (MLflow et H2O)
$dir = "C:\Users\tahaa\OneDrive\Documentos\9rayya3.0\mlops2.0\tp-mlops"

Write-Host "====================================================" -ForegroundColor Cyan
Write-Host "   Demarrage des serveurs Web MLOps (TP 8)          " -ForegroundColor Cyan
Write-Host "====================================================" -ForegroundColor Cyan

# 1. Verifier si MLflow tourne deja sur le port 5000
$port5000 = Get-NetTCPConnection -LocalPort 5000 -ErrorAction SilentlyContinue
if (-not $port5000) {
    Write-Host "[1/2] Lancement de MLflow UI sur port 5000..." -ForegroundColor Yellow
    Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$dir'; & '.venv\Scripts\mlflow.exe' ui --port 5000 --backend-store-uri sqlite:///mlflow.db --host 0.0.0.0"
} else {
    Write-Host "[1/2] MLflow UI tourne deja sur le port 5000." -ForegroundColor Green
}

# 2. Lancement de H2O Flow sur port 54321
$port54321 = Get-NetTCPConnection -LocalPort 54321 -ErrorAction SilentlyContinue
if (-not $port54321) {
    Write-Host "[2/2] Lancement de H2O Flow sur port 54321..." -ForegroundColor Yellow
    $jar = "$dir\.venv\Lib\site-packages\h2o\backend\bin\h2o.jar"
    $temp = [System.IO.Path]::GetTempPath()
    Start-Process powershell -ArgumentList "-NoExit", "-Command", "java -jar '$jar' -port 54321 -ip 127.0.0.1 -log_dir '$temp'"
} else {
    Write-Host "[2/2] H2O tourne deja sur le port 54321." -ForegroundColor Green
}

Write-Host "`nAttente de 3 secondes pour l'initialisation..." -ForegroundColor Gray
Start-Sleep -Seconds 3

# 3. Ouvrir dans le navigateur par defaut
Write-Host "Ouverture des pages dans votre navigateur :" -ForegroundColor Cyan
Write-Host " -> http://127.0.0.1:5000  (MLflow UI)" -ForegroundColor White
Write-Host " -> http://127.0.0.1:54321 (H2O Flow)" -ForegroundColor White

Start-Process "http://127.0.0.1:5000"
Start-Process "http://127.0.0.1:54321"

Write-Host "`nTermine ! Les fenetres restent ouvertes." -ForegroundColor Green

