"""Rutas del proyecto, semilla y parámetros globales del análisis."""

from pathlib import Path

import numpy as np

# Raíz del repositorio (src/liga1/config.py -> dos niveles arriba de src)
ROOT = Path(__file__).resolve().parents[2]

DATA_RAW = ROOT / "data" / "raw"
DATA_PROCESSED = ROOT / "data" / "processed"
FIGURES = ROOT / "figures"
TABLES = ROOT / "tables"
INFORME = ROOT / "informe"

# Semilla única para todo lo que use simulación
SEED = 2026

# Nivel de significancia y de confianza
ALPHA = 0.05
CONF = 1 - ALPHA

# Temporadas de la muestra (fase regular)
TEMPORADAS = (2024, 2025)


def rng(seed: int = SEED) -> np.random.Generator:
    """Generador aleatorio con la semilla fija del proyecto."""
    return np.random.default_rng(seed)
