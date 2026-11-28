"""Dashboard ejecutivo del Hito 3, conectado a data/coyuntura.db.

Ejecución desde la raíz:
    streamlit run dashboard/app.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import hito3  # noqa: E402

OUT = ROOT / "resultados"
DB = ROOT / "data" / "coyuntura.db"
META = 3.0

st.set_page_config(page_title="Inflación Chile | Equipo 06", page_icon="📈", layout="wide")
st.markdown(
    """
    <style>
    .block-container {padding-top: 1.5rem; padding-bottom: 2rem; max-width: 1450px;}
    [data-testid="stMetric"] {background:#f5f8fa; border-left:4px solid #087f70; padding:12px 14px;}
    h1,h2,h3 {color:#183449;}
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner=False)
def cargar() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, dict]:
    info = json.loads((OUT / "resumen.json").read_text(encoding="utf-8"))
    panel, cobertura = hito3.load(info["corte"])  # lectura real desde SQLite
    metricas = pd.read_csv(OUT / "metricas.csv", index_col=0)
    backtest = pd.read_csv(OUT / "backtest.csv", parse_dates=["fecha_objetivo"], index_col="fecha_objetivo")
    return panel, cobertura, metricas, backtest, info


if not DB.exists():
    st.error("No existe data/coyuntura.db. Ejecute primero `python src/carga_db.py --hasta 2026-11-27`.")
    st.stop()

panel, cobertura, metricas, backtest, info = cargar()
ganador = info["winner"]
origen = pd.Timestamp(info["origen"])
objetivo = pd.Timestamp(info["objetivo"])
lo, hi = info["intervalo_empirico_80"]

st.title("Inflación en Chile: monitor y proyección a 12 meses")
st.caption(
    f"Equipo 06 · Ciencia de Datos para Economía, UDP · corte {info['corte']} · "
    "fuentes BCCh y FRED almacenadas en SQLite"
)

c1, c2, c3, c4, c5 = st.columns(5)
ultima = info["latest"]["inflacion"]["valor"]
c1.metric("IPC interanual", f"{ultima:.2f}%", f"{ultima-META:+.2f} pp vs. meta")
c2.metric("Meta BCCh", "3,00%", "centro del rango")
c3.metric(f"Proyección {objetivo:%m/%Y}", f"{info['pred'][ganador]:.2f}%", ganador)
c4.metric("RMSE OOS", f"{metricas.loc[ganador, 'RMSE']:.2f} pp", "36 pronósticos comunes")
c5.metric("Banda empírica 80%", f"{lo:.2f}%–{hi:.2f}%", "descriptiva")

tab1, tab2, tab3, tab4 = st.tabs(["Inflación", "Contexto macro", "Modelos", "Datos y método"])

with tab1:
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=panel.index, y=panel["inflacion"], name="IPC interanual", line=dict(color="#183449", width=2)))
    fig.add_hline(y=META, line_dash="dash", line_color="#087f70", annotation_text="Meta 3%")
    fig.add_trace(go.Scatter(x=[objetivo], y=[info["pred"][ganador]], mode="markers", name=f"Proyección · {ganador}", marker=dict(color="#c26a34", size=12)))
    fig.add_trace(go.Scatter(x=[objetivo, objetivo], y=[lo, hi], mode="lines", name="Banda 10–90%", line=dict(color="#c26a34", width=5)))
    fig.update_layout(title="Inflación histórica y proyección", yaxis_title="% interanual", hovermode="x unified", legend_orientation="h")
    st.plotly_chart(fig)
    a, b = st.columns(2)
    with a:
        corto = panel[["inflacion_mensual", "media3_mensual"]].tail(60).rename(columns={"inflacion_mensual":"Mensual", "media3_mensual":"Media móvil 3m"})
        st.plotly_chart(px.line(corto, title="Presión de precios de corto plazo", labels={"value":"% mensual", "fecha":"Fecha", "variable":"Serie"}))
    with b:
        st.info(
            f"El último IPC interanual es {ultima:.2f}%, {ultima-META:.2f} pp sobre la meta. "
            f"{ganador} proyecta {info['pred'][ganador]:.2f}% a octubre de 2027. "
            "La banda usa cuantiles de errores pseudo fuera de muestra y no garantiza cobertura."
        )

with tab2:
    etiquetas = {
        "tpm":"TPM (nivel)", "imacec":"Imacec (var. 12m)", "dolar":"Dólar (var. 12m)",
        "desempleo":"Desempleo (nivel)", "salarios":"Remuneraciones (var. 12m)",
        "wti":"WTI (var. 12m)", "cobre":"Cobre (var. 12m)", "ipc_eeuu":"IPC EE.UU. (var. 12m)",
        "fed":"Fed Funds (nivel)", "ppi_eeuu":"PPI EE.UU. (var. 12m)", "alimentos":"Alimentos mundiales (var. 12m)",
    }
    seleccion = st.multiselect("Indicadores", list(etiquetas), default=["tpm", "imacec", "dolar"], format_func=etiquetas.get)
    if seleccion:
        contexto = (
            panel[seleccion]
            .rename(columns=etiquetas)
            .rename_axis("fecha")
            .reset_index()
            .melt(id_vars="fecha", var_name="variable", value_name="valor")
        )
        st.plotly_chart(px.line(
                contexto,
                x="fecha",
                y="valor",
                facet_row="variable",
                facet_row_spacing=0.07,
                height=max(420, 220 * len(seleccion)),
                labels={"valor": "Valor", "fecha": "Fecha", "variable": "Indicador"},
            ))
    st.caption("Las correlaciones describen comovimiento, no causalidad. Las series mensuales pueden ser revisadas por sus fuentes.")

with tab3:
    mostrar = ["observado"] + list(metricas.index)
    fig_bt = px.line(backtest[mostrar], title="Backtest expansivo: objetivo observado y pronósticos", labels={"value":"% interanual", "fecha_objetivo":"Objetivo", "variable":"Modelo"})
    fig_bt.update_layout(hovermode="x unified", legend_orientation="h")
    st.plotly_chart(fig_bt)
    tabla = metricas.sort_values("RMSE").copy()
    st.dataframe(tabla.style.format({"RMSE":"{:.3f}", "MAE":"{:.3f}", "R2_OOS":"{:.3f}"}), width="stretch")
    st.caption("R² OOS = 1 − MSE(modelo)/MSE(ingenuo). Un valor positivo mejora al benchmark.")

with tab4:
    st.subheader("Cobertura de las 12 series")
    st.dataframe(cobertura, width="stretch", hide_index=True)
    st.markdown(
        f"""
        **Diseño temporal.** Ventana expansiva y horizonte directo de 12 meses. En cada origen solo se usan
        objetivos ya observados. Los hiperparámetros se congelan con 8 orígenes trimestrales anteriores al test;
        el escalador se ajusta dentro de cada entrenamiento. Evaluación común: {info['eval_inicio']} a {info['eval_fin']}.

        **Disponibilidad.** TPM, Imacec y dólar se rezagan dos meses. El ejercicio es pseudo-OOS porque no se
        dispone de vintages históricos ni calendarios de publicación exactos. Los 36 errores se solapan.

        **Reproducción.** `python src/validar_db.py`, luego `python src/hito3.py --corte {info['corte']}`.
        """
    )

st.divider()
st.caption("Proyecto académico. Las proyecciones son condicionales y no constituyen asesoría ni inferencia causal.")
