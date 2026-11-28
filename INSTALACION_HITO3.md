# Cierre del Hito 3 — instalación y verificación

Este paquete reemplaza únicamente documentación, scripts generadores de documentos y entregables. No modifica la base, los modelos, resultados, dashboard ni credenciales.

1. Desde la raíz del repositorio y en la rama del Hito 3, verificar `git status --short`. Extraer el paquete de cierre en esa carpeta, no en `kit-inicio-coyuntura`.
2. Verificar los cambios, abrir el informe y la presentación, ejecutar `python src/validar_db.py` y, si se desea regenerar los resultados, `python src/hito3.py --corte 2026-11-27`. El modelo ganador de referencia es Lasso macro (RMSE 1,139612; proyección 4,226550%).
3. Abrir el dashboard con `streamlit run dashboard/app.py` desde el entorno del proyecto. El README contiene las instrucciones completas desde cero.
4. Subir exclusivamente archivos del proyecto. No incluir `.env`, `.venv`, bases SQLite ni respaldos. Comprobar las contribuciones reales de todos los integrantes mediante el historial de Git.
5. Abrir el Pull Request hacia main, solicitar revisión del equipo, fusionar cuando esté aprobado e identificar la versión definitiva con el commit o un tag `hito-3`. Entregar informe PDF, presentación (PPT o PDF) y enlace al repositorio según la guía. Se incluyen ambos formatos de presentación.

Pendientes externos: verificar historial individual, estado remoto y réplica completa de extracción en otro equipo; preparar defensa oral. No se garantiza una nota.
