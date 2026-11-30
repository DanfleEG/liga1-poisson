"""Descarga los partidos de la Liga 1 peruana desde TheSportsDB.

Fuente: API gratuita de TheSportsDB (clave pública de prueba "123").
Liga: "Peruvian Primera Division", id 4688. Temporadas 2024 y 2025.

Para cada temporada se recorren las fechas (rondas) desde r=1 hasta que la API
deja de devolver partidos. Cada respuesta se guarda tal cual, byte por byte, en
data/raw/thesportsdb/<temporada>/ronda_XX.json (nunca se modifica). Después se
arma un CSV plano en data/processed/partidos_thesportsdb.csv.

Nota: en TheSportsDB un mismo número de ronda reúne la fecha del Apertura y la
del Clausura. El torneo se asigna en el notebook 01 a partir de la fecha.

Uso (desde la raíz del repo):
    .venv/bin/python src/descarga_datos.py            # descarga lo que falte y arma el CSV
    .venv/bin/python src/descarga_datos.py --offline  # solo arma el CSV desde data/raw
    .venv/bin/python src/descarga_datos.py --forzar   # vuelve a descargar todo
"""

from __future__ import annotations

import argparse
import csv
import json
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "thesportsdb"
CSV_SALIDA = ROOT / "data" / "processed" / "partidos_thesportsdb.csv"

URL = "https://www.thesportsdb.com/api/v1/json/123/eventsround.php?id={liga}&r={ronda}&s={temporada}"
ID_LIGA = 4688
TEMPORADAS = ("2024", "2025")
PAUSA_S = 2.0           # pausa entre llamadas (límite de la versión gratuita)
ESPERA_429_S = 60       # espera base si la API responde 429 (la clave "123" es compartida)
MAX_RONDAS = 60         # tope de seguridad
VACIAS_PARA_PARAR = 2   # se detiene tras dos rondas seguidas sin partidos

COLUMNAS = [
    "id_evento", "temporada", "fecha", "dia", "local", "visitante",
    "goles_local", "goles_visitante", "estadio", "estado",
]


def pedir(url: str, intentos: int = 6) -> bytes:
    """GET con reintentos y espera creciente si la API limita (HTTP 429) o falla."""
    req = urllib.request.Request(url, headers={"User-Agent": "liga1-poisson/0.1 (proyecto academico)"})
    for k in range(intentos):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read()
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as e:
            espera = ESPERA_429_S * (k + 1)
            print(f"  aviso: {e}; reintento en {espera:.0f} s")
            time.sleep(espera)
    raise RuntimeError(f"No se pudo descargar {url}")


def eventos(contenido: bytes) -> list[dict]:
    datos = json.loads(contenido)
    return datos.get("events") or []


def descargar_temporada(temporada: str, forzar: bool) -> None:
    carpeta = RAW / temporada
    carpeta.mkdir(parents=True, exist_ok=True)
    vacias = 0
    for ronda in range(1, MAX_RONDAS + 1):
        archivo = carpeta / f"ronda_{ronda:02d}.json"
        if archivo.exists() and not forzar:
            contenido = archivo.read_bytes()
        else:
            url = URL.format(liga=ID_LIGA, ronda=ronda, temporada=temporada)
            contenido = pedir(url)
            archivo.write_bytes(contenido)
            time.sleep(PAUSA_S)
        n = len(eventos(contenido))
        print(f"{temporada} ronda {ronda:2d}: {n} partidos")
        if n == 0:
            vacias += 1
            if vacias >= VACIAS_PARA_PARAR:
                # Las rondas vacías del final no aportan nada; se borran
                for r in range(ronda - vacias + 1, ronda + 1):
                    (carpeta / f"ronda_{r:02d}.json").unlink(missing_ok=True)
                break
        else:
            vacias = 0

    registro = RAW / f"descarga_{temporada}.txt"
    registro.write_text(
        f"Fuente: {URL.format(liga=ID_LIGA, ronda='{r}', temporada=temporada)}\n"
        f"Descargado o verificado: {datetime.now(timezone.utc).isoformat(timespec='seconds')}\n",
        encoding="utf-8",
    )


def armar_csv() -> int:
    filas = {}
    for archivo in sorted(RAW.glob("*/ronda_*.json")):
        for e in eventos(archivo.read_bytes()):
            filas[e["idEvent"]] = {
                "id_evento": e["idEvent"],
                "temporada": e.get("strSeason"),
                "fecha": e.get("intRound"),
                "dia": e.get("dateEventLocal") or e.get("dateEvent"),
                "local": e.get("strHomeTeam"),
                "visitante": e.get("strAwayTeam"),
                "goles_local": e.get("intHomeScore"),
                "goles_visitante": e.get("intAwayScore"),
                "estadio": e.get("strVenue") or "",
                "estado": e.get("strStatus") or "",
            }
    CSV_SALIDA.parent.mkdir(parents=True, exist_ok=True)
    orden = sorted(filas.values(), key=lambda f: (f["temporada"], f["dia"] or "", f["id_evento"]))
    with CSV_SALIDA.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNAS)
        w.writeheader()
        w.writerows(orden)
    return len(orden)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--offline", action="store_true", help="no descarga, solo arma el CSV")
    p.add_argument("--forzar", action="store_true", help="vuelve a descargar aunque exista el archivo")
    args = p.parse_args()
    if not args.offline:
        for t in TEMPORADAS:
            descargar_temporada(t, args.forzar)
    n = armar_csv()
    print(f"CSV con {n} partidos en {CSV_SALIDA.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
