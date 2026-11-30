"""Exportación de tablas, figuras y números para el informe en LaTeX.

Regla del proyecto: ningún número del informe se escribe a mano. Las tablas se
guardan como .tex en tables/, las figuras en figures/ y los números sueltos como
macros de LaTeX en tables/numeros.tex (por ejemplo \\lambdaLocal).
"""

from __future__ import annotations

import re
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from liga1.config import FIGURES, TABLES

NUMEROS_TEX = TABLES / "numeros.tex"

# Paleta categórica (orden fijo) y tintas de texto
AZUL = "#2a78d6"      # serie 1: observado / local
NARANJA = "#eb6834"   # serie 2: esperado Poisson / visitante
AQUA = "#1baf7a"      # serie 3
GRIS = "#52514e"      # texto secundario, ejes


def estilo_figuras() -> None:
    """Estilo común y sobrio para todas las figuras."""
    plt.rcParams.update(
        {
            "figure.figsize": (6.0, 3.6),
            "figure.dpi": 110,
            "savefig.dpi": 300,
            "savefig.bbox": "tight",
            "font.size": 10,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "axes.grid.axis": "y",
            "grid.alpha": 0.3,
            "axes.edgecolor": GRIS,
            "axes.labelcolor": "#0b0b0b",
            "xtick.color": GRIS,
            "ytick.color": GRIS,
            "legend.frameon": False,
            "axes.formatter.use_locale": False,
        }
    )


def guardar_figura(fig: plt.Figure, nombre: str) -> Path:
    """Guarda la figura en figures/<nombre>.pdf (vectorial, para LaTeX) y .png."""
    FIGURES.mkdir(parents=True, exist_ok=True)
    ruta = FIGURES / f"{nombre}.pdf"
    fig.savefig(ruta)
    fig.savefig(FIGURES / f"{nombre}.png")
    return ruta


def guardar_tabla(
    df: pd.DataFrame,
    nombre: str,
    *,
    decimales: int = 3,
    index: bool = False,
    column_format: str | None = None,
) -> Path:
    """Exporta un DataFrame a tables/<nombre>.tex como tabular de booktabs.

    Solo se exporta el entorno tabular; el título, la nota y la etiqueta se
    ponen en el .tex del informe para respetar el formato APA.
    """
    TABLES.mkdir(parents=True, exist_ok=True)
    estilo = df.style.format(precision=decimales, decimal=".", thousands="", na_rep="")
    if not index:
        estilo = estilo.hide(axis="index")
    tex = estilo.to_latex(
        hrules=True,
        column_format=column_format or ("l" + "r" * (len(df.columns) - 1)),
    )
    tex = tex.replace("%", r"\%")  # en LaTeX % inicia un comentario
    ruta = TABLES / f"{nombre}.tex"
    ruta.write_text(tex, encoding="utf-8")
    return ruta


def _nombre_macro_valido(nombre: str) -> None:
    if not re.fullmatch(r"[A-Za-z]+", nombre):
        raise ValueError(f"Macro LaTeX inválida: {nombre!r} (solo letras, sin números)")


def guardar_numero(nombre: str, valor: float | int | str, decimales: int = 3) -> str:
    """Registra un número como macro de LaTeX en tables/numeros.tex.

    Si la macro ya existe se reemplaza. En el informe se usa como \\<nombre>.
    """
    _nombre_macro_valido(nombre)
    if isinstance(valor, str):
        texto = valor
    elif isinstance(valor, int) or float(valor).is_integer() and decimales == 0:
        texto = f"{int(valor)}"
    else:
        texto = f"{valor:.{decimales}f}"

    TABLES.mkdir(parents=True, exist_ok=True)
    lineas = []
    if NUMEROS_TEX.exists():
        lineas = [
            ln
            for ln in NUMEROS_TEX.read_text(encoding="utf-8").splitlines()
            if not ln.startswith(f"\\newcommand{{\\{nombre}}}")
        ]
    lineas.append(f"\\newcommand{{\\{nombre}}}{{{texto}}}")
    NUMEROS_TEX.write_text("\n".join(sorted(lineas)) + "\n", encoding="utf-8")
    return texto


def formato_p(p: float, decimales: int = 3) -> str:
    """Valor p al estilo APA: '< 0.001' si es muy pequeño; si no, con 3 decimales."""
    umbral = 10 ** (-decimales)
    return f"< {umbral:.{decimales}f}" if p < umbral else f"{p:.{decimales}f}"


def guardar_p(nombre: str, p: float) -> str:
    """Macro con la expresión completa en modo matemático: '$p < 0.001$' o '$p = 0.034$'."""
    txt = formato_p(p)
    expr = f"$p {txt}$" if txt.startswith("<") else f"$p = {txt}$"
    return guardar_numero(nombre, expr)
