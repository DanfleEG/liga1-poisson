"""Carga y limpieza de los partidos descargados de TheSportsDB.

Criterios (registrados en la bitácora del proyecto, nota S13 04 del vault):
1. Solo partidos con estado FT (terminado) y marcador registrado. Se excluyen
   los aplazados (POST) y cancelados (CANC), que son avisos de reprogramación o
   partidos que nunca se jugaron, y los walkover (WO), cuyo marcador es
   administrativo y no refleja goles jugados.
2. Nombres de equipos unificados entre temporadas (EQUIVALENCIAS).
3. Torneo (Apertura o Clausura): en cada temporada cada par de equipos se
   enfrenta una vez por torneo. El primer partido del par es del Apertura y el
   segundo del Clausura. Así un partido reprogramado no cambia de torneo.
"""

from __future__ import annotations

import pandas as pd

from liga1.config import DATA_PROCESSED

CSV_CRUDO = DATA_PROCESSED / "partidos_thesportsdb.csv"
CSV_LIMPIO = DATA_PROCESSED / "partidos_limpios.csv"

# Mismo club con nombres distintos según la temporada en TheSportsDB
EQUIVALENCIAS = {
    "FBC Melgar": "Melgar",
    "Sport Boys Association": "Sport Boys",
    "Carlos A Mannucci": "Carlos A. Mannucci",
    "Union Comercio": "Unión Comercio",
}

MOTIVOS_EXCLUSION = {
    "POST": "Aplazado sin marcador (reprogramado o no jugado)",
    "CANC": "Cancelado",
    "WO": "Walkover (marcador administrativo)",
}


def cargar_crudo() -> pd.DataFrame:
    """Lee el CSV plano armado por src/descarga_datos.py."""
    df = pd.read_csv(CSV_CRUDO, dtype={"id_evento": str})
    df["dia"] = pd.to_datetime(df["dia"])
    return df


def normalizar_equipos(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    for col in ("local", "visitante"):
        df[col] = df[col].replace(EQUIVALENCIAS)
    return df


def separar_validos(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Devuelve (partidos válidos, registros excluidos con su motivo)."""
    valido = (df["estado"] == "FT") & df["goles_local"].notna() & df["goles_visitante"].notna()
    excluidos = df.loc[~valido].copy()
    excluidos["motivo"] = excluidos["estado"].map(MOTIVOS_EXCLUSION).fillna("Otro")
    validos = df.loc[valido].copy()
    validos[["goles_local", "goles_visitante"]] = validos[["goles_local", "goles_visitante"]].astype(int)
    return validos, excluidos


def asignar_torneo(df: pd.DataFrame) -> pd.DataFrame:
    """Primer partido de cada par de equipos en la temporada: Apertura; segundo: Clausura."""
    df = df.copy()
    df["par"] = [" | ".join(sorted(p)) for p in zip(df["local"], df["visitante"])]
    df = df.sort_values(["temporada", "dia", "id_evento"])
    orden = df.groupby(["temporada", "par"]).cumcount()
    if (orden > 1).any():
        raise ValueError("Hay pares de equipos con más de dos partidos en una temporada")
    df["torneo"] = orden.map({0: "Apertura", 1: "Clausura"})
    return df.drop(columns="par")


def limpiar() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Aplica todos los pasos. Devuelve (crudo, limpio, excluidos)."""
    crudo = cargar_crudo()
    validos, excluidos = separar_validos(normalizar_equipos(crudo))
    limpio = asignar_torneo(validos)
    limpio["total_goles"] = limpio["goles_local"] + limpio["goles_visitante"]
    limpio["diferencia"] = limpio["goles_local"] - limpio["goles_visitante"]
    columnas = [
        "id_evento", "temporada", "torneo", "fecha", "dia", "local", "visitante",
        "goles_local", "goles_visitante", "total_goles", "diferencia", "estadio",
    ]
    limpio = limpio[columnas].sort_values(["temporada", "dia", "id_evento"]).reset_index(drop=True)
    return crudo, limpio, excluidos


def cargar_limpio() -> pd.DataFrame:
    """Datos limpios para los notebooks 02 en adelante."""
    df = pd.read_csv(CSV_LIMPIO, dtype={"id_evento": str}, parse_dates=["dia"])
    return df
