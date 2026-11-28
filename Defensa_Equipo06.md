# Defensa oral · Equipo 06

**Duración objetivo:** 15 minutos. Reparto sugerido (no acredita contribuciones): persona 1 láminas 1–4 (5:15), persona 2 láminas 5–7 (4:45), persona 3 láminas 8–11 (5:00). Las notas del PPT son una pauta de ensayo; ajusten el ritmo al tiempo real y practiquen todos los bloques. Cualquier integrante puede ser consultado sobre cualquier parte.

## Preguntas y respuestas breves

**1. ¿Cuál es la pregunta de investigación?** Si agregar predictores macroeconómicos mejora el pronóstico de inflación interanual chilena a 12 meses frente a la historia del IPC. En el test común, Lasso macro mejora RMSE y MAE, pero el hallazgo sigue sujeto a muestra pequeña y selección de modelo.

**2. ¿Por qué 12 meses?** Es el horizonte definido en la propuesta; permite evaluar persistencia y efectos rezagados de política monetaria. Proyectamos el dato puntual de inflación anual en octubre de 2027, no toda la senda mensual.

**3. ¿Cómo calculan la inflación?** 100 × (IPC del mes / IPC del mismo mes del año anterior − 1). Para octubre de 2026 resulta 4,52 %. SQL usa LAG(12) sobre un calendario completo.

**4. ¿Para qué sirven las tres tablas?** Temas clasifica; series contiene catálogo, fuente, frecuencia y unidad; observaciones guarda valor y fecha. La clave compuesta (id_serie, fecha) evita duplicados.

**5. ¿Dónde se usa SQL realmente?** sql/06_panel_mensual.sql se ejecuta desde load() en src/hito3.py. JOIN integra las tablas, GROUP BY y AVG llevan datos diarios a frecuencia mensual; LAG con PARTITION BY calcula las variaciones dentro de cada serie. Una cuadrícula completa conserva los meses faltantes.

**6. ¿Por qué hay 5.567 NULL?** Principalmente días sin datos en series diarias y un dato de IPC estadounidense. No los convertimos a cero; AVG ignora NULL. Si falta un predictor requerido, la fila no entra al modelo.

**7. ¿Qué pasó con las APIs?** Fallaba la autenticación antigua del BCCh. Se migró a token; las 12 series se descargaron correctamente con corte 27/11/2026. FRED usa API key. Las claves permanecen en .env.

**8. ¿Por qué no usan noviembre?** El mes está incompleto a la fecha de corte. Incluir su promedio parcial sería inconsistente con meses completos. El último IPC conocido es octubre.

**9. ¿Qué significan ADF y KPSS?** ADF contrasta raíz unitaria; KPSS contrasta estacionariedad. Para inflación anual p=0,815 y p=0,077 respectivamente: ninguna hipótesis se rechaza al 5 %, resultado no concluyente. El nivel IPC sí muestra evidencia de no estacionariedad. ARIMA seleccionado usa una diferencia.

**10. ¿Qué significa ARIMA(1,1,0)?** Un rezago autorregresivo, una diferencia, ningún término de media móvil. Se pronostican 12 pasos y se toma el último.

**11. ¿Qué hacen Ridge, Lasso y Elastic Net?** Ridge usa penalización L2; Lasso usa L1 y puede llevar coeficientes exactamente a cero; Elastic Net combina ambas. Siempre se estandariza dentro del entrenamiento.

**12. ¿Cómo se eligieron hiperparámetros?** Con ocho orígenes temporales anteriores al test. Ridge macro eligió alpha=100; Lasso macro alpha=1; Elastic Net eligió alpha=1 y l1_ratio=0,5. Son elecciones condicionales a la rejilla y a una calibración pequeña.

**13. ¿Por qué estandarizar?** Ridge, Lasso y Elastic Net penalizan magnitudes de coeficientes. Variables en distintas escalas alterarían la penalización. StandardScaler se ajusta dentro de cada entrenamiento, nunca con datos futuros.

**14. ¿Qué predictores usan?** Inflación contemporánea y rezagos 1, 3, 6 y 12. Los modelos macro añaden TPM, variación anual de Imacec y variación anual del dólar, todos rezagados dos meses. Otras series se usan como contexto.

**15. ¿Por qué no usar todos los indicadores?** Parsimonia con una muestra mensual limitada y mecanismos diferenciados: demanda, política monetaria y costos importados. Añadir predictores no garantiza una mejora. No se seleccionaron por el ranking de correlaciones del período completo.

**16. ¿Cómo evitaron look-ahead?** En cada origen t, las regresiones directas solo entrenan con orígenes s tales que s+12 ≤ t. Los predictores macro están rezagados, los parámetros se calibran antes del test y se reestima en ventana expansiva. No tenemos vintages ni fechas exactas, por lo que no afirmamos ausencia absoluta de sesgo de revisión.

**17. ¿Cuándo se calibró y evaluó?** Ocho orígenes cada tres meses, dic. 2019–sep. 2021; evaluación de 36 orígenes nov. 2022–oct. 2025 con objetivos nov. 2023–oct. 2026. El ajuste final usa 166 filas elegibles.

**18. ¿Qué es benchmark ingenuo?** Repite la inflación vigente para proyectar t+12. Es una comparación exigente y fácil de replicar.

**19. ¿Cómo se calculan RMSE y MAE?** RMSE = raíz de la media de errores cuadrados; MAE = media de errores absolutos. Ambos en puntos porcentuales; RMSE penaliza más errores grandes.

**20. ¿Qué significa R² OOS=0,892?** Para Lasso macro, el MSE es 89,2 % menor que el benchmark ingenuo. No es el R² de una regresión dentro de muestra.

**21. ¿Cuál fue el ganador?** Lasso macro: RMSE 1,140 y MAE 0,759, frente a 3,461 y 2,154 del ingenuo. Ridge macro queda en RMSE 2,630. No se afirma significancia porque hay 36 errores solapados y no existe test independiente posterior a la selección.

**22. ¿Por qué analizar subperíodos?** La media global puede esconder inestabilidad. Entre los modelos mostrados en la tabla, Lasso macro tiene el menor RMSE en los dos primeros bloques de 12 objetivos; Ridge macro es levemente mejor en el último (1,029 frente a 1,073). La evidencia sigue siendo descriptiva.

**23. ¿Cómo se calcula el intervalo?** Sumamos al pronóstico Lasso los cuantiles 10 y 90 de sus 36 errores observado menos pronosticado. Resultado 3,26–5,51 %. Es una banda descriptiva, no una cobertura probabilística garantizada.

**24. ¿Qué explica los riesgos?** Dólar, energía y precios internacionales podrían presionar costos; debilidad de actividad y desempleo podrían moderar demanda. No son efectos causales estimados.

**25. ¿Qué reveló Lasso?** En el ajuste final deja distinto de cero solo el coeficiente estandarizado del Imacec rezagado. Eso muestra parsimonia predictiva, pero no prueba que el Imacec cause inflación ni garantiza estabilidad de la selección.

**26. ¿Qué pasó con SARIMA y Elastic Net?** SARIMA se calibró temporalmente pero tuvo RMSE OOS 6,990; Elastic Net macro obtuvo 1,364. Se conservan como comparadores y no se eligen por complejidad.

**27. ¿Qué cambiarían con más tiempo?** Vintages y calendarios exactos de publicación; calibración más larga; test independiente posterior a la selección; intervalos conformales con evaluación de cobertura y corrección por errores solapados.

**28. ¿Cómo reproducir?** Instalar dependencias, configurar token y API key, ejecutar carga_db.py, validar_db.py y hito3.py con fecha de corte fija; luego `streamlit run dashboard/app.py`. Las revisiones de las fuentes pueden cambiar el snapshot.
