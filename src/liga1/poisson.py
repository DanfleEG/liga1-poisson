"""Herramientas de inferencia para datos de conteo con el modelo Poisson."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats


# ---------------------------------------------------------------------------
# Supuestos
# ---------------------------------------------------------------------------
@dataclass
class ResultadoPrueba:
    estadistico: float
    gl: float | None
    p_valor: float

    def as_dict(self) -> dict:
        return {"estadistico": self.estadistico, "gl": self.gl, "p_valor": self.p_valor}


def indice_dispersion(x: np.ndarray) -> ResultadoPrueba:
    """Prueba del índice de dispersión: D = sum (x - xbar)^2 / xbar ~ chi2(n-1) bajo Poisson.

    Bilateral: D grande indica sobredispersión (varianza > media) y D pequeño,
    subdispersión.
    """
    x = np.asarray(x, dtype=float)
    n = x.size
    d = ((x - x.mean()) ** 2).sum() / x.mean()
    cola_sup = stats.chi2.sf(d, n - 1)
    cola_inf = stats.chi2.cdf(d, n - 1)
    return ResultadoPrueba(d, n - 1, min(1.0, 2 * min(cola_sup, cola_inf)))


def tabla_frecuencias_poisson(x: np.ndarray, max_valor: int | None = None) -> pd.DataFrame:
    """Frecuencias observadas y esperadas bajo Poisson(xbar) para 0, 1, ..., max_valor.

    La última fila acumula la cola superior (max_valor o más), de modo que las
    esperadas suman n.
    """
    x = np.asarray(x, dtype=int)
    n, lam = x.size, x.mean()
    max_valor = int(x.max()) if max_valor is None else max_valor
    k = np.arange(max_valor + 1)
    obs = np.array([(x == v).sum() for v in k[:-1]] + [(x >= max_valor).sum()])
    prob = stats.poisson.pmf(k, lam)
    prob[-1] = stats.poisson.sf(max_valor - 1, lam)
    etiquetas = [str(v) for v in k[:-1]] + [f"{max_valor}+"]
    return pd.DataFrame({"goles": etiquetas, "observado": obs, "esperado": n * prob})


def agrupar_colas(tabla: pd.DataFrame, minimo: float = 5.0) -> pd.DataFrame:
    """Une las categorías de la cola superior hasta que todas las esperadas sean >= minimo."""
    t = tabla.copy().reset_index(drop=True)
    while len(t) > 2 and t["esperado"].iloc[-1] < minimo:
        ult, pen = t.iloc[-1], t.iloc[-2]
        base = pen["goles"].rstrip("+")
        t = t.iloc[:-2]
        t.loc[len(t)] = [f"{base}+", pen["observado"] + ult["observado"], pen["esperado"] + ult["esperado"]]
    return t


def bondad_ajuste_poisson(x: np.ndarray, minimo: float = 5.0) -> tuple[ResultadoPrueba, pd.DataFrame]:
    """Ji cuadrado de bondad de ajuste a la Poisson con lambda estimado (gl = k - 1 - 1)."""
    t = agrupar_colas(tabla_frecuencias_poisson(x), minimo)
    chi2 = (((t["observado"] - t["esperado"]) ** 2) / t["esperado"]).sum()
    gl = len(t) - 2
    return ResultadoPrueba(chi2, gl, stats.chi2.sf(chi2, gl)), t


# ---------------------------------------------------------------------------
# Comparación de dos tasas Poisson
# ---------------------------------------------------------------------------
def comparar_tasas(t1: int, n1: int, t2: int, n2: int) -> dict:
    """Prueba condicional exacta de H0: lambda1 = lambda2 (bilateral).

    Si T1 ~ Poisson(n1 lambda1) y T2 ~ Poisson(n2 lambda2) son independientes,
    T1 | T1 + T2 = N ~ Binomial(N, n1 lambda1 / (n1 lambda1 + n2 lambda2)).
    Bajo H0 la probabilidad es n1 / (n1 + n2).
    """
    res = stats.binomtest(int(t1), int(t1 + t2), n1 / (n1 + n2), alternative="two-sided")
    return {
        "lambda1": t1 / n1,
        "lambda2": t2 / n2,
        "razon": (t1 / n1) / (t2 / n2),
        "p_valor": res.pvalue,
    }
