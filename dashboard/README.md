# Dashboard Python

Desde la raíz del repositorio:

```bash
source .venv/bin/activate
streamlit run dashboard/app.py
```

La aplicación lee `data/coyuntura.db` en modo lectura mediante `src/hito3.py` y usa los resultados reproducibles de `resultados/`. Si cambia el corte o la base, ejecute antes `python src/hito3.py --corte AAAA-MM-DD`.
