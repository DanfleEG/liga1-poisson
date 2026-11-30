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


# ---------------------------------------------------------------------------
# Intervalos de confianza para una tasa Poisson
# ---------------------------------------------------------------------------
def ic_exacto(t: int, n: int, conf: float = 0.95) -> tuple[float, float]:
    """Intervalo exacto (Garwood) basado en la ji cuadrado, con T = suma de los conteos.

    [chi2_{a/2, 2T} / 2n , chi2_{1-a/2, 2T+2} / 2n]
    """
    a = 1 - conf
    li = stats.chi2.ppf(a / 2, 2 * t) / (2 * n) if t > 0 else 0.0
    ls = stats.chi2.ppf(1 - a / 2, 2 * t + 2) / (2 * n)
    return li, ls


def ic_wald(t: int, n: int, conf: float = 0.95) -> tuple[float, float]:
    """Intervalo de Wald (asintótico por el TLC): xbar +- z sqrt(xbar / n)."""
    lam = t / n
    z = stats.norm.ppf(1 - (1 - conf) / 2)
    ee = np.sqrt(lam / n)
    return lam - z * ee, lam + z * ee


def ic_verosimilitud(t: int, n: int, conf: float = 0.95) -> tuple[float, float]:
    """Intervalo de razón de verosimilitud: {lambda : -2 [l(lambda) - l(lambda_hat)] <= chi2_1(conf)}."""
    from scipy.optimize import brentq

    lam = t / n
    corte = stats.chi2.ppf(conf, 1)

    def dev(l):
        return 2 * (t * np.log(lam / l) - n * (lam - l)) - corte

    return brentq(dev, 1e-9, lam), brentq(dev, lam, lam * 10 + 10)


# ---------------------------------------------------------------------------
# Pruebas de H0: lambda_L = lambda_V
# ---------------------------------------------------------------------------
def prueba_condicional(tl: int, tv: int, conf: float = 0.95) -> dict:
    """Prueba binomial condicional (mismo número de partidos para local y visitante).

    T_L | N ~ Binomial(N, p), p = lambda_L / (lambda_L + lambda_V). H0: p = 1/2 frente a
    H1: p > 1/2 (lambda_L > lambda_V). El intervalo de p es el exacto de
    Clopper-Pearson y se transforma a la razón lambda_L / lambda_V = p / (1 - p).
    """
    n_tot = tl + tv
    res = stats.binomtest(tl, n_tot, 0.5, alternative="greater")
    bil = stats.binomtest(tl, n_tot, 0.5, alternative="two-sided")
    ci = bil.proportion_ci(confidence_level=conf, method="exact")
    cota = res.proportion_ci(confidence_level=conf, method="exact").low  # cota inferior unilateral
    razon = lambda q: q / (1 - q)
    return {
        "N": n_tot, "T_L": tl, "p_hat": tl / n_tot,
        "p_valor": res.pvalue,
        "ic_p": (ci.low, ci.high), "cota_inf_p": cota,
        "razon": razon(tl / n_tot), "ic_razon": (razon(ci.low), razon(ci.high)),
        "cota_inf_razon": razon(cota),
    }


def prueba_rv(tl: int, tv: int, n: int) -> dict:
    """Razón de verosimilitud para H0: lambda_L = lambda_V con n partidos en cada grupo.

    -2 log Lambda = 2 [T_L log(lam_L / lam_0) + T_V log(lam_V / lam_0)] ~ chi2_1 bajo H0,
    con lam_0 = (T_L + T_V) / 2n. Para la alternativa unilateral se usa la raíz con
    signo r = sign(lam_L - lam_V) sqrt(-2 log Lambda) ~ N(0, 1).
    """
    lam_l, lam_v, lam_0 = tl / n, tv / n, (tl + tv) / (2 * n)
    g2 = 2 * (tl * np.log(lam_l / lam_0) + tv * np.log(lam_v / lam_0))
    r = np.sign(lam_l - lam_v) * np.sqrt(g2)
    return {"estadistico": g2, "p_bilateral": stats.chi2.sf(g2, 1), "r": r, "p_valor": stats.norm.sf(r)}


def prueba_pareada(x: np.ndarray, y: np.ndarray, conf: float = 0.95) -> dict:
    """Prueba z pareada sobre D = X - Y (TLC). No requiere independencia dentro del partido.

    H0: E(D) = 0 frente a H1: E(D) > 0. Intervalo bilateral para lambda_L - lambda_V.
    """
    d = np.asarray(x, float) - np.asarray(y, float)
    n = d.size
    ee = d.std(ddof=1) / np.sqrt(n)
    z = d.mean() / ee
    zc = stats.norm.ppf(1 - (1 - conf) / 2)
    return {"d_bar": d.mean(), "s_d": d.std(ddof=1), "ee": ee, "z": z,
            "p_valor": stats.norm.sf(z), "ic": (d.mean() - zc * ee, d.mean() + zc * ee)}


def ic_diferencia_independientes(tl: int, tv: int, n: int, conf: float = 0.95) -> tuple[float, float]:
    """Wald para lambda_L - lambda_V suponiendo independencia: (lam_L - lam_V) +- z sqrt((lam_L + lam_V) / n)."""
    zc = stats.norm.ppf(1 - (1 - conf) / 2)
    dif, ee = (tl - tv) / n, np.sqrt((tl + tv) / n / n)
    return dif - zc * ee, dif + zc * ee


# ---------------------------------------------------------------------------
# Potencia de la prueba binomial condicional (H1: lambda_L > lambda_V)
# ---------------------------------------------------------------------------
def valor_critico_binomial(N: np.ndarray, alpha: float = 0.05) -> np.ndarray:
    """Menor c tal que P(Bin(N, 1/2) >= c) <= alpha (región crítica T_L >= c)."""
    N = np.asarray(N)
    return stats.binom.isf(alpha, N, 0.5).astype(int) + 1


def potencia_exacta(lam_l: float, lam_v: float, n: int, alpha: float = 0.05) -> float:
    """Potencia incondicional exacta de la prueba binomial condicional.

    Se promedia la potencia condicional P(T_L >= c(N) | N) sobre N ~ Poisson(n (lam_L + lam_V)).
    """
    mu = n * (lam_l + lam_v)
    p1 = lam_l / (lam_l + lam_v)
    N = np.arange(max(0, int(mu - 12 * np.sqrt(mu))), int(mu + 12 * np.sqrt(mu)) + 1)
    pot_cond = stats.binom.sf(valor_critico_binomial(N, alpha) - 1, N, p1)
    return float((stats.poisson.pmf(N, mu) * pot_cond).sum())


def potencia_normal(lam_l: float, lam_v: float, n: int, alpha: float = 0.05) -> float:
    """Aproximación normal con N fijo en su media n (lam_L + lam_V)."""
    N = n * (lam_l + lam_v)
    p1 = lam_l / (lam_l + lam_v)
    z = stats.norm.ppf(1 - alpha)
    return float(stats.norm.sf((0.5 + z * 0.5 / np.sqrt(N) - p1) / np.sqrt(p1 * (1 - p1) / N)))


def tamano_muestral(lam_l: float, lam_v: float, potencia: float = 0.8, alpha: float = 0.05) -> int:
    """Menor número de partidos n con potencia exacta >= potencia (búsqueda binaria)."""
    lo, hi = 1, 2
    while potencia_exacta(lam_l, lam_v, hi, alpha) < potencia:
        hi *= 2
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if potencia_exacta(lam_l, lam_v, mid, alpha) >= potencia:
            hi = mid
        else:
            lo = mid
    return hi


def potencia_simulada(lam_l: float, lam_v: float, n: int, B: int, gen: np.random.Generator,
                      alpha: float = 0.05) -> float:
    """Proporción de rechazos al simular B temporadas de n partidos con goles Poisson."""
    tl = gen.poisson(lam_l, size=(B, n)).sum(axis=1)
    tv = gen.poisson(lam_v, size=(B, n)).sum(axis=1)
    return float(np.mean(tl >= valor_critico_binomial(tl + tv, alpha)))


# ---------------------------------------------------------------------------
# Comparación de la ventaja de local entre dos grupos (extensión de altura)
# ---------------------------------------------------------------------------
def comparar_ventaja(tl_a: int, tv_a: int, tl_b: int, tv_b: int, conf: float = 0.95) -> dict:
    """H0: lamL_a/lamV_a = lamL_b/lamV_b frente a H1: la razón es mayor en el grupo a.

    Con goles Poisson independientes, la razón de razones
    rho = (lamL_a/lamV_a) / (lamL_b/lamV_b) es el odds ratio de la tabla
    [[T_L,a, T_V,a], [T_L,b, T_V,b]] (el número de partidos se cancela). Condicionando
    en los márgenes se usa la prueba exacta de Fisher (unilateral). El intervalo es
    el de Wald en escala logarítmica, con EE = sqrt(1/T_L,a + 1/T_V,a + 1/T_L,b + 1/T_V,b).
    Se agrega la razón de verosimilitud G para la tabla 2x2.
    """
    tabla = np.array([[tl_a, tv_a], [tl_b, tv_b]])
    fisher = stats.fisher_exact(tabla, alternative="greater")
    rho = (tl_a / tv_a) / (tl_b / tv_b)
    ee = np.sqrt((1 / tabla).sum())
    z = stats.norm.ppf(1 - (1 - conf) / 2)
    g = stats.chi2_contingency(tabla, correction=False, lambda_="log-likelihood")
    return {"rho": rho, "ic_rho": (rho * np.exp(-z * ee), rho * np.exp(z * ee)),
            "p_fisher": fisher.pvalue, "G": g.statistic, "p_G_bilateral": g.pvalue}
