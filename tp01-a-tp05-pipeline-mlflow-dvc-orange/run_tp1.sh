#!/bin/bash
# Rejoue l'integralite du TP en une commande
PYTHON_CMD="python"
if [ -f "./.venv/Scripts/python.exe" ]; then
    PYTHON_CMD="./.venv/Scripts/python.exe"
elif [ -f "./.venv/bin/python" ]; then
    PYTHON_CMD="./.venv/bin/python"
fi

export PYTHONUTF8=1

# 1. Donnees
$PYTHON_CMD donnees.py

# 2. Serie d'entrainements
for p in "100 4" "200 8" "300 12" "500 16" "600 24"; do
    set -- $p
    $PYTHON_CMD src/train.py "$1" "$2"
done

echo "TP1 termine - consultez http://127.0.0.1:5000"
