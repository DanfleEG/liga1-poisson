# ¿Anota más el local? Ventaja de local en la Liga 1 peruana con un modelo Poisson

Trabajo final del curso **Inferencia Estadística** (Universidad Nacional Agraria La Molina, ciclo 2026-II).

Se modelan los goles por partido del equipo local y del visitante en la fase regular de la Liga 1 peruana (temporadas 2024 y 2025) como variables Poisson, y se contrasta si la tasa de goles del local es mayor que la del visitante. Como extensión se estudia si la ventaja es mayor cuando el local juega en altura.

> 🚧 En desarrollo. Los resultados se agregarán al terminar el análisis.

## Métodos
- Estimación por máxima verosimilitud y momentos, con sus propiedades (suficiencia, insesgadez, eficiencia de Cramér-Rao, consistencia)
- Verificación de supuestos: índice de dispersión, bondad de ajuste ji cuadrado, independencia y estabilidad entre temporadas
- Intervalos de confianza exactos (ji cuadrado) y de Wald
- Prueba binomial condicional, razón de verosimilitud y prueba pareada como chequeo de robustez
- Análisis de potencia analítico y por simulación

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
make notebooks    # ejecuta el análisis completo
make informe      # compila informe/main.pdf (requiere LaTeX con latexmk y biber)
```
Toda simulación usa la semilla `2026`. Todas las cifras, tablas y figuras del informe se generan desde el código.

## Datos
Partidos de la Liga 1 peruana descargados de la API gratuita de [TheSportsDB](https://www.thesportsdb.com) (liga 4688) con `src/descarga_datos.py`. La API pública de ESPN se usó como verificación cruzada.

## Autores
- Danilo David Estrella Guerra
- Jose Enmanuel Vargas Cespedes
