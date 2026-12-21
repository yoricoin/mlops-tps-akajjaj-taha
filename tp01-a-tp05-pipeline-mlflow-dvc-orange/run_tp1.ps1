# rejoue l'integralite du TP en une commande
$env:PYTHONUTF8 = "1"
$pythonCmd = if (Test-Path ".\.venv\Scripts\python.exe") { ".\.venv\Scripts\python.exe" } else { "python" }

# 1. Donnees
& $pythonCmd donnees.py

# 2. Serie d'entrainements
foreach ($p in '100 4', '200 8', '300 12', '500 16', '600 24') {
    $a = $p -split ' '
    & $pythonCmd src/train.py $a[0] $a[1]
}

Write-Host 'TP1 termine - consultez http://127.0.0.1:5000'
