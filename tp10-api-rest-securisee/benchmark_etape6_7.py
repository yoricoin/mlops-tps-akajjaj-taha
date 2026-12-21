"""Benchmark pour les étapes 6 et 7 du TP 10 avec subprocess et attente de socket."""
import concurrent.futures as cf
import os
import socket
import statistics
import subprocess
import sys
import time
import requests

CORPS = {"montant": 1800, "anciennete": 30, "freq_24h": 4, "nuit": 1}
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

def mesurer_charge(url, n, c):
    def une():
        t = time.perf_counter()
        r = requests.post(url, json=CORPS, timeout=30)
        r.raise_for_status()
        return (time.perf_counter() - t) * 1000

    debut = time.perf_counter()
    with cf.ThreadPoolExecutor(c) as ex:
        lat = sorted(ex.map(lambda _: une(), range(n)))
    total = time.perf_counter() - debut
    req_s = n / total
    med = statistics.median(lat)
    p95 = lat[int(0.95 * n)]
    print(f"{n} requetes, {c} clients : {req_s:.1f} req/s, mediane {med:.1f} ms, p95 {p95:.1f} ms")
    return {"req_s": round(req_s, 1), "med": round(med, 1), "p95": round(p95, 1)}

def main():
    print("1. Lancement du serveur normal (api.main:app sur port 8000)...")
    proc_norm = subprocess.Popen([PYTHON_EXE, "-m", "uvicorn", "api.main:app", "--port", "8000"])
    if not attendre_port(8000):
        print("Erreur: port 8000 injoignable")
        proc_norm.kill()
        return

    print("--- Etape 6 : Modele charge une seule fois (200 req, 1 client) ---")
    res_norm = mesurer_charge("http://127.0.0.1:8000/v1/predict", 200, 1)

    print("--- Etape 7 : 1 processus, 20 clients (400 req) ---")
    res_1w = mesurer_charge("http://127.0.0.1:8000/v1/predict", 400, 20)
    proc_norm.terminate()
    proc_norm.wait()
    time.sleep(1)

    print("\n2. Lancement du serveur lent (api.main_lent:app sur port 8001)...")
    proc_lent = subprocess.Popen([PYTHON_EXE, "-m", "uvicorn", "api.main_lent:app", "--port", "8001"])
    if not attendre_port(8001):
        print("Erreur: port 8001 injoignable")
        proc_lent.kill()
        return

    print("--- Etape 6 : Modele recharge a chaque requete (200 req, 1 client) ---")
    res_lent = mesurer_charge("http://127.0.0.1:8001/v1/predict", 200, 1)
    proc_lent.terminate()
    proc_lent.wait()
    time.sleep(1)

    print("\n3. Lancement du serveur 2 workers (api.main:app sur port 8000 avec 2 workers)...")
    proc_2w = subprocess.Popen([PYTHON_EXE, "-m", "uvicorn", "api.main:app", "--port", "8000", "--workers", "2"])
    if not attendre_port(8000):
        print("Erreur: port 8000 avec 2 workers injoignable")
        proc_2w.kill()
        return

    print("--- Etape 7 : 2 processus, 20 clients (400 req) ---")
    res_2w = mesurer_charge("http://127.0.0.1:8000/v1/predict", 400, 20)
    proc_2w.terminate()
    proc_2w.wait()

    print("\n==========================================")
    print("BILAN OFFICIEL MESURES ETAPES 6 & 7")
    print("==========================================")
    print(f"| Modele charge une seule fois    | {res_norm['req_s']} req/s | {res_norm['med']} ms | {res_norm['p95']} ms |")
    print(f"| Modele recharge a chaque appel  | {res_lent['req_s']} req/s | {res_lent['med']} ms | {res_lent['p95']} ms |")
    print(f"| 1 processus, 20 clients         | {res_1w['req_s']} req/s | {res_1w['med']} ms | {res_1w['p95']} ms |")
    print(f"| 2 processus, 20 clients         | {res_2w['req_s']} req/s | {res_2w['med']} ms | {res_2w['p95']} ms |")

if __name__ == "__main__":
    main()
