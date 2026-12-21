"""Script d'automatisation de la Partie C du TP 10 (Attaques 1, 2, 4, 5, 6)."""
import os
import socket
import subprocess
import sys
import time

PYTHON_EXE = os.path.abspath(r"..\.venv\Scripts\python.exe")

def attendre_port(port, timeout=10):
    debut = time.time()
    while time.time() - debut < timeout:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.5):
                return True
        except OSError:
            time.sleep(0.1)
    return False

def main():
    with open(".env") as f:
        api_key = f.read().strip().split("=")[1]
    print(f"Cle API chargee : {api_key}")

    print("\n--- Demarrage de api.brouillon (Port 8001, HTTP) ---")
    proc_brouillon = subprocess.Popen([PYTHON_EXE, "-m", "uvicorn", "api.brouillon:app", "--port", "8001"])
    if not attendre_port(8001):
        print("Erreur: brouillon port 8001 injoignable")
        return

    print("--- Demarrage de api.main_securisee (Port 8443, HTTPS) ---")
    proc_sec = subprocess.Popen([
        PYTHON_EXE, "-m", "uvicorn", "api.main_securisee:app", "--port", "8443",
        "--env-file", ".env",
        "--ssl-certfile", "certs/server.pem",
        "--ssl-keyfile", "certs/server.key"
    ])
    if not attendre_port(8443):
        print("Erreur: main_securisee port 8443 injoignable")
        proc_brouillon.kill()
        return

    print("\n==========================================")
    print("1. TEST PRATIQUE 2 : ATTAQUE PAR DICTIONNAIRE (deviner_cle.py)")
    print("==========================================")
    print("-> Sur le brouillon (http://localhost:8001/v1/predict) :")
    subprocess.run([PYTHON_EXE, "attaques/deviner_cle.py", "http://localhost:8001/v1/predict"])
    print("\n-> Sur la version securisee (https://localhost:8443/v1/predict) :")
    subprocess.run([PYTHON_EXE, "attaques/deviner_cle.py", "https://localhost:8443/v1/predict"])

    print("\n==========================================")
    print("2. TEST PRATIQUE 4 : ENTRÉES PIÉGÉES (entrees_piegees.py)")
    print("==========================================")
    print("-> Sur le brouillon (cle=admin) :")
    subprocess.run([PYTHON_EXE, "attaques/entrees_piegees.py", "http://localhost:8001/v1/predict", "admin"])
    print("\n-> Sur la version securisee (cle forte) :")
    subprocess.run([PYTHON_EXE, "attaques/entrees_piegees.py", "https://localhost:8443/v1/predict", api_key])

    print("\n==========================================")
    print("3. TEST PRATIQUE 5 : LIMITE DE DEBIT (inonder.py - 100 req)")
    print("==========================================")
    print("-> Sur le brouillon (100 req) :")
    subprocess.run([PYTHON_EXE, "attaques/inonder.py", "http://localhost:8001/v1/predict", "admin", "100"])
    print("\n-> Sur la version securisee (100 req, limite=60/min) :")
    subprocess.run([PYTHON_EXE, "attaques/inonder.py", "https://localhost:8443/v1/predict", api_key, "100"])

    print("\n==========================================")
    print("4. TEST PRATIQUE 6 : ERREURS DISCRETES (provoquer_erreur.py)")
    print("==========================================")
    print("-> Sur le brouillon (debug=True) :")
    subprocess.run([PYTHON_EXE, "attaques/provoquer_erreur.py", "http://localhost:8001/v1/predict", "admin"])
    print("\n-> Sur la version securisee :")
    subprocess.run([PYTHON_EXE, "attaques/provoquer_erreur.py", "https://localhost:8443/v1/predict", api_key])

    print("\nArret des serveurs web...")
    proc_brouillon.terminate()
    proc_sec.terminate()
    proc_brouillon.wait()
    proc_sec.wait()
    print("Serveurs arretes proprement.")

if __name__ == "__main__":
    main()

