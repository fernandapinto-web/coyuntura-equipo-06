# Coyuntura Equipo 06 — Inflación en Chile

Proyecto semestral de la asignatura **Ciencia de Datos para Economía (ICO09425)**.

## Integrantes

- Fernanda Pinto Morales
- Diego Elvenberg Contreras
- Jorge López Sanhueza

## Tema

**Inflación en Chile (IPC)**

### Variable objetivo

Inflación en Chile, medida como la **variación interanual del Índice de Precios al Consumidor (IPC)**.

### Horizonte de proyección

12 meses.

## Pregunta de investigación

¿En qué medida la incorporación de variables asociadas a la actividad económica, política monetaria y factores externos permite mejorar la proyección de la inflación interanual en Chile a 12 meses respecto de un modelo basado únicamente en su dinámica histórica?

## Fuentes y reproducción

Fuentes efectivas: 8 series BCCh (incluidas series del INE difundidas por la BDE) y 4 FRED. Corte: 2026-11-27. La base no se versiona. El dashboard es Python, no Power BI (guía Hito 3).

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
# Completar BCCH_TOKEN y FRED_API_KEY en .env (no subir a GitHub).
python src/carga_db.py --hasta 2026-11-27
python src/validar_db.py
python src/hito3.py --corte 2026-11-27
streamlit run dashboard/app.py
```

Para reproducir con una base ya descargada, omitir únicamente carga_db.py. Las APIs pueden revisar series históricas: el corte no congela vintages. Los resultados entregados corresponden al snapshot validado el 27/11/2026. No usar modo demo.

## Estructura

- `src/config.py`: catálogo y credenciales de entorno.
- `src/extraccion.py`, `src/carga_db.py`: extracción oficial y carga SQLite (12 series obligatorias).
- `src/validar_db.py`: auditoría.
- `sql/01_esquema.sql`: tres tablas relacionadas; `sql/06_panel_mensual.sql`: JOIN, GROUP BY, calendario mensual y LAG por serie.
- `src/hito3.py`: análisis, calibración, evaluación y figuras reproducibles.
- `notebooks/04_analisis_inflacion_chile.ipynb`: relato ejecutable del Hito 3; importa la fuente única anterior.
- `dashboard/app.py`: dashboard Streamlit conectado a SQLite y a los resultados finales.
- `resultados/`: CSV, JSON y PNG generados automáticamente.
- `Informe_Hito3_Equipo06.pdf`: informe final de 10 páginas.
- `Presentacion_Hito3_Equipo06.pptx`, `Presentacion_Hito3_Equipo06.pdf` y `Defensa_Equipo06.md`: defensa de 11 láminas (PDF exportado del PPTX) y banco de 28 preguntas.
- `scripts/generar_informe.py` y `scripts/generar_presentacion_pdf.py`: regeneración del informe y de una versión alternativa del PDF de la defensa a partir de los resultados. La versión final de la presentación PDF se exporta del PPTX editable.

## Método y resultados

IPC interanual = 100*(IPC_t/IPC_t-12 - 1). Se excluye noviembre incompleto de los promedios mensuales. Tasas y salarios (ya en variación anual) no se vuelven a diferenciar porcentualmente; dólar, Imacec y precios externos se expresan en variación interanual. No se imputan faltantes; la cuadrícula mensual completa conserva huecos. Predictores macro: TPM, Imacec y dólar rezagados 2 meses; IPC contemporáneo y rezagos 1, 3, 6 y 12 meses. Origen t refiere al último IPC conocido, publicado en t+1; se aproxima emisión al día 20 de t+1. No se disponen de vintages históricos ni calendarios exactos; evaluación pseudo fuera de muestra.

Calibración temporal previa al test (8 orígenes trimestrales, 2019-12 a 2021-09) para ARIMA, SARIMA, Ridge, Lasso y Elastic Net. Ventana expansiva; para regresión directa t+12 solo se entrena con objetivos observados hasta t. La estandarización se ajusta dentro de cada entrenamiento. La evaluación usa 36 objetivos comunes (nov-2023 a oct-2026). La selección es por RMSE; no existe un test independiente posterior y los errores a 12 meses se solapan. La banda usa los cuantiles 10 y 90% de errores OOS y es descriptiva.

| Modelo | RMSE | MAE | R2 OOS |
|---|---:|---:|---:|
| Ingenuo | 3.461 | 2.154 | 0.000 |
| ARIMA(1,1,0) | 3.335 | 2.122 | 0.071 |
| SARIMA | 6.990 | 5.360 | -3.080 |
| Ridge solo IPC | 2.651 | 2.046 | 0.413 |
| Ridge macro | 2.630 | 2.061 | 0.422 |
| Lasso solo IPC | 2.650 | 2.050 | 0.413 |
| **Lasso macro** | **1.140** | **0.759** | **0.892** |
| Elastic Net macro | 1.364 | 1.090 | 0.845 |

La base contiene 19.324 filas, 5.567 NULL, 12 series, 0 duplicados y 0 huérfanas. El IPC de octubre de 2026 es 4,52%. Lasso macro proyecta 4,23% para octubre de 2027 (banda empírica 3,26–5,51%). En el ajuste final, la penalización L1 deja distinto de cero solo el coeficiente estandarizado del Imacec rezagado; esto es selección predictiva inestable, no evidencia causal.

## Lectura económica y alcance

La inflación observada supera la meta del 3%; el modelo seleccionado estima moderación parcial, no retorno completo. Lasso macro reduce 89,2% el MSE frente al ingenuo y obtiene el menor RMSE en los dos primeros bloques de 12 objetivos; Ridge macro es levemente mejor en el último (1,029 frente a 1,073). El indicador mensual y su media móvil son descriptivos y no están desestacionalizados.

El código usa IPC en tasa interanual, ARIMA/SARIMA y modelos lineales regularizados. ADF no rechaza raíz unitaria para inflación en la muestra previa al test; KPSS no rechaza estacionariedad al 5%, por lo que la evidencia es inconcluyente. En la calibración, Lasso macro (α=1 y 10) y Elastic Net macro (l1_ratio=0,5 y 0,8 con α=1) empatan en la rejilla de calibración. El código elige el primer mínimo en el orden de la rejilla, sin consultar el test. Los hiperparámetros no son únicos. Los 8 orígenes de calibración son pocos y Lasso puede ser inestable con predictores correlacionados. La banda usa los mismos 36 errores empleados para comparar modelos y no constituye un intervalo calibrado independientemente.

## Seguridad y entrega

Nunca subir `.env`, `.venv`, `data/*.db` ni respaldos. Los integrantes deben verificar sus contribuciones reales mediante commits y pull requests; identificar la versión final con el tag `hito-3` solo después de revisar y fusionar el PR.

Fuentes: https://si3.bcentral.cl/estadisticas/Principal1/Web_Services/documentacion.html, https://fred.stlouisfed.org/docs/api/fred/ y https://www.bcentral.cl/areas/politica-monetaria.
