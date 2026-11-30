"""Descarga de ESPN el estadio y la ciudad de cada partido de la Liga 1 (2024 y 2025).

Fuente: API pública de ESPN, sin clave. Se pide mes por mes porque los rangos
largos fallan:
    https://site.api.espn.com/apis/site/v2/sports/soccer/per.1/scoreboard?dates=AAAAMM

Cada respuesta se guarda tal cual en data/raw/espn/AAAAMM.json y se arma
data/processed/sedes_espn.csv con fecha, local, visitante, goles, estadio y ciudad.
Sirve para la extensión de altura (notebook 06) y como verificación cruzada.

Uso: .venv/bin/python src/descarga_espn.py [--offline]
"""

from __future__ import annotations

import argparse
import csv
import json
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "espn"
CSV_SALIDA = ROOT / "data" / "processed" / "sedes_espn.csv"
URL = "https://site.api.espn.com/apis/site/v2/sports/soccer/per.1/scoreboard?dates={mes}"
MESES = [f"{a}{m:02d}" for a in (2024, 2025) for m in range(1, 13)]
COLUMNAS = ["id_espn", "dia", "local", "visitante", "goles_local", "goles_visitante",
            "estado", "estadio", "ciudad"]


def descargar(mes: str) -> None:
    archivo = RAW / f"{mes}.json"
    if archivo.exists():
        return
    req = urllib.request.Request(URL.format(mes=mes), headers={"User-Agent": "liga1-poisson/0.1 (proyecto academico)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        archivo.write_bytes(r.read())
    time.sleep(1.0)


def armar_csv() -> int:
    filas = []
    for archivo in sorted(RAW.glob("*.json")):
        for e in json.loads(archivo.read_bytes()).get("events", []):
            c = e["competitions"][0]
            equipos = {t["homeAway"]: t for t in c["competitors"]}
            venue = c.get("venue") or {}
            filas.append({
                "id_espn": e["id"],
                "dia": e["date"][:10],
                "local": equipos["home"]["team"]["displayName"],
                "visitante": equipos["away"]["team"]["displayName"],
                "goles_local": equipos["home"].get("score"),
                "goles_visitante": equipos["away"].get("score"),
                "estado": c["status"]["type"]["name"],
                "estadio": venue.get("fullName", ""),
                "ciudad": (venue.get("address") or {}).get("city", ""),
            })
    CSV_SALIDA.parent.mkdir(parents=True, exist_ok=True)
    with CSV_SALIDA.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNAS)
        w.writeheader()
        w.writerows(sorted(filas, key=lambda x: (x["dia"], x["id_espn"])))
    return len(filas)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--offline", action="store_true")
    args = p.parse_args()
    RAW.mkdir(parents=True, exist_ok=True)
    if not args.offline:
        for mes in MESES:
            descargar(mes)
            print("descargado", mes)
    print(f"CSV con {armar_csv()} partidos en {CSV_SALIDA.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
