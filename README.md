# ¿Anota más el local? Ventaja de local en la Liga 1 peruana con un modelo Poisson

Trabajo final del curso **Inferencia Estadística** (Universidad Nacional Agraria La Molina, ciclo 2026-II).

Se modelan los goles por partido del equipo local y del visitante en la fase regular de la Liga 1 peruana (temporadas 2024 y 2025) como variables Poisson, y se contrasta si la tasa de goles del local es mayor que la del visitante. Como extensión se estudia si la ventaja es mayor cuando el local juega en altura.

📄 **Informe completo:** [`informe/main.pdf`](informe/main.pdf)

## Resultados principales

Con 634 partidos de fase regular:

| | Local | Visitante |
|---|---|---|
| Goles por partido (EMV) | **1.609** | **1.027** |
| IC 95% exacto | [1.512, 1.711] | [0.949, 1.109] |

- **Sí hay ventaja de local.** El local anota 0.58 goles más por partido (IC 95%: 0.44 a 0.72) y su tasa es 1.57 veces la del visitante (IC 95%: 1.42 a 1.73). La prueba binomial condicional exacta da p < 0.001, y la razón de verosimilitud y una prueba pareada robusta coinciden.
- **El modelo Poisson se sostiene:** media y varianza parecidas, buena bondad de ajuste y goles del local y del visitante sin dependencia apreciable.
- **Potencia:** una ventaja de 0.3 goles por partido se detecta con 80% de potencia con un solo torneo (168 partidos).
- **Altura:** no hay evidencia de que la ventaja de local sea mayor en estadios por encima de 2500 m. La diferencia aparente en sentido contrario desaparece al excluir a los tres clubes grandes de Lima, lo que apunta a una confusión con la calidad de los equipos.

![Goles observados y esperados bajo Poisson](figures/frecuencias_goles.png)

## Métodos
- Estimación por máxima verosimilitud y momentos, con sus propiedades (suficiencia, insesgadez, eficiencia de Cramér-Rao, consistencia)
- Verificación de supuestos: índice de dispersión, bondad de ajuste ji cuadrado, independencia y estabilidad entre temporadas
- Intervalos de confianza exactos (ji cuadrado), de Wald y de razón de verosimilitud
- Prueba binomial condicional, razón de verosimilitud y prueba pareada como chequeo de robustez
- Análisis de potencia exacto y por simulación
- Extensión: comparación de la ventaja de local entre altura y llano (prueba exacta de Fisher sobre la razón de razones)

## Estructura
```
data/raw/          respuestas crudas de la API, sin modificar
data/processed/    datos limpios
notebooks/         01_limpieza → 06_altura
src/liga1/         funciones reutilizables
figures/, tables/  salidas generadas por el código
informe/           informe en LaTeX (APA 7)
```

## Reproducir
```bash
git clone <repo> && cd liga1-poisson
make setup        # entorno virtual y dependencias con versiones fijas
make all          # ejecuta los seis notebooks y compila informe/main.pdf (LaTeX con latexmk y biber)
```
Toda simulación usa la semilla `2026`. Todas las cifras, tablas y figuras del informe se generan desde el código.

## Datos
Partidos de la Liga 1 peruana descargados de la API gratuita de [TheSportsDB](https://www.thesportsdb.com) (liga 4688) con `src/descarga_datos.py`. La API pública de ESPN (`src/descarga_espn.py`) se usó como verificación cruzada y para las sedes. Las altitudes de las ciudades sede están en `data/raw/estadios_altitud.csv`, con su fuente.

## Autores
- Danilo David Estrella Guerra
- Jose Enmanuel Vargas Cespedes
