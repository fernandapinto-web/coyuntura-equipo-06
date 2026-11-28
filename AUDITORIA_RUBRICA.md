# Auditoría de cierre — Hito 3

Fecha de auditoría: 2026-11-27. Los puntajes son una autoevaluación trazable, no una garantía de nota.

| Dimensión | Máximo | Estimación | Evidencia principal | Brecha o cautela |
|---|---:|---:|---|---|
| Datos y automatización | 10 | 10 | 12 series oficiales BCCh/FRED; 19.324 observaciones; corte, cobertura, unidades, transformaciones y NULL documentados | Las fuentes pueden revisar su historia |
| SQL | 15 | 15 | Tres tablas con claves; `sql/06_panel_mensual.sql` usa JOIN, GROUP BY y LAG con PARTITION BY; Python consume la consulta | Ninguna brecha material detectada |
| Análisis económico | 20 | 19 | Informe y notebook cubren inflación, actividad, TPM, empleo, dólar, salarios y factores externos; correlaciones y rezagos; efectos base y riesgos | El análisis es descriptivo y no identifica causalidad |
| Modelación | 25 | 24 | ADF/KPSS, ACF/PACF; ocho modelos; calibración previa; ventana expansiva; horizonte 12; escalado por entrenamiento; 36 objetivos comunes; RMSE, MAE y R² OOS | Pseudo-OOS con datos revisados, 8 orígenes de calibración, errores solapados y banda no calibrada en muestra independiente |
| Dashboard Python | 10 | 10 | Streamlit lee SQLite; cinco KPI, historia, meta, contexto, backtest, banda, errores y cobertura | Requiere base local generada por el pipeline |
| GitHub y reproducibilidad | 10 | 9 | Entorno `.venv`, versiones fijadas, kernel corregido, README, scripts generadores, rama propia y exclusiones de secretos/base | Falta réplica independiente en otro computador con credenciales propias |
| Defensa oral | 10 | 9 | Presentación PDF de 11 láminas para 15 minutos, dashboard y 25 preguntas con respuestas | La versión editable PPTX no se incluye porque quedó desactualizada respecto del resultado definitivo |
| **Total estimado** | **100** | **96** |  |  |

## Resultado reproducible de referencia

- Ganador: Lasso macro.
- RMSE 1,139612; MAE 0,758900; R² OOS 0,891551.
- IPC octubre de 2026: 4,524224%.
- Proyección octubre de 2027: 4,226550%.
- Banda empírica 10–90%: 3,255089%–5,511841%.

## Controles ejecutados

- `src/validar_db.py`: OK; 12 series, 0 duplicados y 0 observaciones huérfanas.
- `pip check`: sin dependencias rotas.
- Notebook Hito 3 ejecutado con `.venv/bin/python`: 6 celdas de código, 0 errores.
- Dashboard: prueba automatizada con 5 métricas, 4 pestañas y 0 excepciones.
- Informe: 10 páginas; presentación: 11 láminas; ambos revisados visualmente.
- `.env`, `.venv` y `data/*.db`: ignorados y ausentes del índice de Git.

## Pendientes que no deben ocultarse

1. Construir vintages y fechas de publicación reales para un backtest estrictamente en tiempo real.
2. Validar la selección de Lasso y la banda en una muestra futura independiente.
3. Replicar instalación y extracción completa en un segundo equipo.
4. Regenerar una versión PPTX editable desde el PDF definitivo si la entrega formal la exige.
