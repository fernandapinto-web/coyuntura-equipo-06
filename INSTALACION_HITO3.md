# Incorporar al repositorio local (Mac / VS Code)

Este paquete contiene solo archivos de cierre. No sustituye el repositorio completo. No contiene `.env`, tokens, contraseñas ni bases de datos. Conserva el proyecto local, su `.venv` y `data/coyuntura.db` actualizada.

1. Descarga el ZIP en Descargas. Desde la raíz de `coyuntura-equipo-06`, verifica `git status` antes de extraer. Si la ruta coincide, ejecuta `unzip -o "$HOME/Downloads/Entrega_Hito3_Equipo06.zip" -d .`. Se reemplazan solamente los archivos incluidos (README, scripts, plantilla .env.example, gráficos y entregables). No incluyas el ZIP en Git.
2. Ejecuta `.venv/bin/python src/validar_db.py` y `.venv/bin/python src/hito3.py --corte 2026-11-27`. Confirma RMSE 1,139612 para Lasso macro y proyección 4,226550. El script genera todas las cifras y gráficos; el informe y la presentación PDF son versiones estáticas del mismo corte.
3. Inicia el dashboard con `.venv/bin/streamlit run dashboard/app.py`. Revisa el informe, la presentación y la defensa. No subas `.env`, `.venv`, `data/*.db` ni respaldos. `git check-ignore .env data/coyuntura.db` debe identificar ambos como ignorados.
4. Agrega explícitamente los archivos que corresponden a tu aporte real y registra commits descriptivos. Revisa con los compañeros y abre un pull request desde la rama del Hito 3. Una vez integrado y revisado, identifica la entrega final con `git tag hito-3` y `git push origin hito-3` desde la versión definitiva. No fabricar contribuciones ni crear commits en nombre de otra persona.

Pendiente: comprobar en otro computador la instalación desde cero y el acceso a las APIs; verificar historial individual de commits, merge/tag y entrega formal. La nota depende de la rúbrica y de la defensa. No se garantiza un 7,0.
