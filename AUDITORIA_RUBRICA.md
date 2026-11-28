# Auditoría de cierre — Hito 3 · Equipo 06

Corte de datos: 27/11/2026. Revisión complementaria del árbol del commit `b3b37f1c03e93da982f14039c8520b3811290d99` y de la base SQLite del mismo corte, realizada en un entorno separado. Esta matriz no constituye una calificación docente.

| Dimensión | Máximo | Evidencia revisada | Cautela / pendiente |
|---|---:|---|---|
| Informe y análisis económico | 20 | Informe de 10 páginas, diagnóstico, proyección, mecanismos y riesgos; corrección de conclusión por subperíodos | Interpretación descriptiva, no causal |
| Base de datos y SQL | 15 | Validación SQLite OK; 3 tablas; JOIN, GROUP BY, AVG, calendario completo y LAG por serie consumidos por Python | Se revisó la copia de la base, no una nueva extracción |
| Datos y automatización | 10 | Catálogo 12 series BCCh/FRED; pipeline programático, manejo de faltantes y errores; 19.324 filas | No se volvieron a consultar las APIs |
| Modelación | 25 | Se reprodujeron calibración y backtest de los cinco modelos regularizados; 36 objetivos comunes; comparación de métricas de los ocho modelos; entrenamiento y escalado temporales | Pseudo-OOS; fechas aproximadas, sin vintages; ocho orígenes de calibración; errores solapados; selección y banda sin test independiente |
| Dashboard Python | 10 | Código Streamlit conectado a SQLite, cinco KPI, cuatro pestañas; figura reproducible desde el modelo | Prueba interactiva de Codex reportada previamente; no reejecutada en la revisión complementaria |
| GitHub y reproducibilidad | 10 | README, dependencias, notebook, SQL y scripts; archivo Git exportado sin .env ni bases; cálculos regularizados reproducidos fuera del Mac | Verificar historial de cada integrante, PR, commit final y réplica de APIs desde cero |
| Defensa oral | 10 | PPTX y PDF sincronizados, 11 láminas, notas y guía de 28 preguntas | La exposición y dominio de cada integrante deben evaluarse presencialmente |
| **Total posible** | **100** | | **Sin nota estimada automática** |

## Comprobaciones numéricas independientes

- SQLite: 12/12 series, 19.324 observaciones, 5.567 NULL, 0 duplicados, 0 huérfanas. El panel mensual coincide con `resultados/panel.csv` salvo redondeo de coma flotante (diferencia máxima 1,5e-14), incluido el patrón de faltantes.
- Se reprodujeron los 36 pronósticos de Ridge solo IPC, Ridge macro, Lasso solo IPC, Lasso macro y Elastic Net macro (diferencia máxima absoluta menor que 1e-12), y los RMSE de calibración de sus rejillas (diferencias de redondeo).
- Lasso macro: RMSE 1,139612; MAE 0,758900; R² OOS 0,891551. Proyección 4,226550%; banda empírica 3,255089%–5,511841%. Ajuste final: 166 filas; único coeficiente estandarizado distinto de cero: Imacec t−2 (0,157221).
- Se recalcularon las métricas de los ocho modelos a partir del CSV de backtest; no se reestimaron los ARIMA/SARIMA en esta revisión complementaria.
- El código restringe los objetivos de entrenamiento a s+12 ≤ t y ajusta StandardScaler dentro de cada entrenamiento. Los rezagos macro son de dos meses. No se encontró filtración directa de valores futuros en las regresiones regularizadas. Esto no elimina el sesgo potencial por revisión histórica ni la incertidumbre de disponibilidad exacta.
- Calibración: 8 orígenes de diciembre 2019 a septiembre 2021. Lasso macro α=1 y α=10 empatan; Elastic Net α=1 con l1_ratio 0,5 y 0,8 también. Se conserva el primer mínimo de la rejilla, según el código; no se reoptimiza con el test.
- Subperíodos: Lasso macro lidera por RMSE los dos primeros bloques; Ridge macro el tercero (1,029 frente a 1,073). Esta interpretación reemplaza la afirmación contradictoria anterior.

## Entrega y controles pendientes

La guía del Hito 3 acepta presentación PPT o PDF; se incluyen ambos para facilitar la exposición y la edición. La versión definitiva debe identificarse con el commit o tag real tras la integración. El ZIP exportado de Git no contiene su historial completo; no permite verificar la autoría ni las contribuciones individuales. Tampoco se verificaron el historial remoto ni la autenticación actual. No afirmar cumplimiento de estos requisitos antes de comprobarlos. La revisión de la copia actual no certifica ausencia de credenciales en commits históricos.
