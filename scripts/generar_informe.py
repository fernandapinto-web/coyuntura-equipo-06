"""Genera el informe PDF del Hito 3 desde resultados reproducibles."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "resultados"
PDF = ROOT / "Informe_Hito3_Equipo06.pdf"

FONT_DIR = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
pdfmetrics.registerFont(TTFont("DejaVu", FONT_DIR / "DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("DejaVu-Bold", FONT_DIR / "DejaVuSans-Bold.ttf"))

NAVY = colors.HexColor("#183449")
TEAL = colors.HexColor("#087f70")
ORANGE = colors.HexColor("#c26a34")
LIGHT = colors.HexColor("#eef3f5")
MID = colors.HexColor("#526575")

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="BodyES", fontName="DejaVu", fontSize=8.7, leading=11.4, textColor=NAVY, spaceAfter=5))
styles.add(ParagraphStyle(name="TitleES", fontName="DejaVu-Bold", fontSize=25, leading=29, textColor=NAVY, alignment=TA_LEFT, spaceAfter=10))
styles.add(ParagraphStyle(name="H1ES", fontName="DejaVu-Bold", fontSize=15, leading=18, textColor=NAVY, spaceAfter=7))
styles.add(ParagraphStyle(name="H2ES", fontName="DejaVu-Bold", fontSize=10.5, leading=13, textColor=TEAL, spaceBefore=5, spaceAfter=4))
styles.add(ParagraphStyle(name="SmallES", fontName="DejaVu", fontSize=7.3, leading=9.2, textColor=MID))
styles.add(ParagraphStyle(name="HeaderES", fontName="DejaVu-Bold", fontSize=7.3, leading=9.2, textColor=colors.white))
styles.add(ParagraphStyle(name="Callout", fontName="DejaVu-Bold", fontSize=12, leading=15, textColor=TEAL, alignment=TA_CENTER))
styles.add(ParagraphStyle(name="CenterES", fontName="DejaVu", fontSize=8.5, leading=11, textColor=NAVY, alignment=TA_CENTER))


def p(text: str, style: str = "BodyES") -> Paragraph:
    return Paragraph(text, styles[style])


def fmt(x: float, n: int = 2) -> str:
    return f"{x:.{n}f}".replace(".", ",")


def tabla(rows, widths, header=True, font=7.2):
    contenido=[]
    for i,row in enumerate(rows):
        estilo="HeaderES" if header and i==0 else "SmallES"
        contenido.append([p(str(c), estilo) for c in row])
    t = Table(contenido, colWidths=widths, repeatRows=1 if header else 0, hAlign="LEFT")
    commands = [
        ("FONTNAME", (0, 0), (-1, -1), "DejaVu"),
        ("FONTSIZE", (0, 0), (-1, -1), font),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("GRID", (0, 0), (-1, -1), .25, colors.HexColor("#c8d2d8")),
    ]
    if header:
        commands += [("BACKGROUND", (0, 0), (-1, 0), NAVY), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("FONTNAME", (0, 0), (-1, 0), "DejaVu-Bold")]
    for i in range(1 if header else 0, len(rows)):
        if i % 2 == 0:
            commands.append(("BACKGROUND", (0, i), (-1, i), LIGHT))
    t.setStyle(TableStyle(commands))
    return t


def imagen(path: str, width: float, height: float) -> Image:
    im = Image(str(OUT / path), width=width, height=height)
    im.hAlign = "CENTER"
    return im


def cabecera(canvas, doc):
    canvas.saveState()
    canvas.setFont("DejaVu", 7)
    canvas.setFillColor(MID)
    canvas.drawString(42, 20, "UDP / Ciencia de Datos para Economía / Equipo 06")
    canvas.drawRightString(letter[0] - 42, 20, str(doc.page))
    canvas.restoreState()


def main():
    info = json.loads((OUT / "resumen.json").read_text(encoding="utf-8"))
    met = pd.read_csv(OUT / "metricas.csv", index_col=0)
    sub = pd.read_csv(OUT / "metricas_subperiodos.csv")
    stat = pd.read_csv(OUT / "estacionariedad.csv")
    cov = pd.read_csv(OUT / "cobertura.csv")
    win = info["winner"]
    forecast = info["pred"][win]
    lo, hi = info["intervalo_empirico_80"]
    story = []

    # 1. Portada y resumen ejecutivo
    story += [Spacer(1, 18), p("UNIVERSIDAD DIEGO PORTALES · ESCUELA DE INGENIERÍA COMERCIAL", "SmallES"),
              p("Monitor de coyuntura y proyección macroeconómica", "TitleES"),
              p("Inflación en Chile a 12 meses", "H1ES"),
              p("Hito 3 | Ciencia de Datos para Economía (ICO09425)<br/>Fernanda Pinto Morales · Diego Elvenberg Contreras · Jorge López Sanhueza<br/>Fecha de corte: 27 de noviembre de 2026", "BodyES"),
              Spacer(1, 12), p("Resumen ejecutivo", "H1ES"),
              p("¿Incorporar variables macroeconómicas mejora la proyección de la inflación interanual chilena a 12 meses frente a modelos basados solo en su historia? En este ejercicio pseudo fuera de muestra, la respuesta es favorable bajo Lasso macro, pero condicionada por una calibración pequeña y por la ausencia de vintages históricos."),
              tabla([["IPC oct. 2026", "Proyección oct. 2027", "RMSE ganador"],
                     [f"{fmt(info['latest']['inflacion']['valor'])} %", f"{fmt(forecast)} %", f"{fmt(met.loc[win,'RMSE'],3)} pp"]], [150,150,150]),
              Spacer(1,8),
              p(f"{win} obtiene RMSE {fmt(met.loc[win,'RMSE'],3)}, MAE {fmt(met.loc[win,'MAE'],3)} y R² OOS {fmt(met.loc[win,'R2_OOS'],3)} en 36 objetivos comunes. El ingenuo registra RMSE {fmt(met.loc['Ingenuo','RMSE'],3)}. La proyección de {fmt(forecast)}% implica moderación desde 4,52%, sin retorno completo a la meta de 3%. La banda empírica 80% es {fmt(lo)}%-{fmt(hi)}% y no garantiza cobertura."),
              p("En el ajuste final, Lasso deja distinto de cero solo el Imacec rezagado. Esta selección es predictiva y puede ser inestable: no identifica causalidad. El resultado debe leerse junto con el benchmark, la sensibilidad por subperíodos y las limitaciones de disponibilidad de datos.")]

    # 2. Datos y arquitectura
    story += [PageBreak(), p("1. Datos y arquitectura del pipeline", "H1ES"),
              p("El proyecto usa 12 series oficiales: ocho BCCh (incluidas estadísticas INE difundidas por la BDE) y cuatro FRED. Se solicitaron datos desde 2010 hasta el 27/11/2026. Noviembre incompleto se excluye del panel de modelación."),
              tabla([["Serie / código", "Frec.", "Unidad / transformación"]] + [
                  [r.nombre + " · " + r.id_serie, r.frecuencia, r.unidad] for r in cov.itertuples()
              ], [270,38,142], font=6.7),
              p("Automatización e integridad", "H2ES"),
              p("API -> SQLite -> SQL -> Python -> dashboard e informe. La carga actualiza la base solo si responden las 12 series. El token BCCh y la API key FRED viven en `.env`, ignorado por Git. `temas`, `series` y `observaciones` se relacionan mediante claves; `(id_serie, fecha)` es la clave primaria compuesta."),
              p(f"Auditoría real: {info['filas']:,} filas, {info['faltantes']:,} NULL, 0 duplicados y 0 observaciones huérfanas. Los NULL provienen principalmente de calendarios diarios y no se reemplazan por cero.".replace(",", "."))]

    # 3. Coyuntura
    story += [PageBreak(), p("2. Diagnóstico de coyuntura", "H1ES"),
              p(f"La inflación alcanzó {fmt(info['pico'])}% en {pd.Timestamp(info['pico_fecha']):%m/%Y}. En octubre de 2026 se ubica en {fmt(info['latest']['inflacion']['valor'])}%, {fmt(info['brecha_meta'])} pp sobre la meta. La variación mensual es {fmt(info['inflacion_mensual'])}% y su media móvil de tres meses {fmt(info['media3_mensual'])}%; ninguna está desestacionalizada."),
              imagen("dashboard.png", 17.2*cm, 10.6*cm),
              p("Actividad, política monetaria y mercado laboral", "H2ES"),
              p("La TPM promedio de octubre es 4,50%. El Imacec de septiembre cae 0,06% interanual y el desempleo de octubre llega a 9,98%, señales compatibles con debilidad de demanda, sin identificar una brecha de producto. Las remuneraciones suben 7,74% anual y pueden sostener costos y demanda."),
              p("El IPoM de septiembre de 2026 del BCCh describió inflación alrededor de 4% y debilidad de la economía, con riesgos de costos aún relevantes. Nuestro modelo es académico e independiente: no replica ni reemplaza el escenario oficial [1].", "SmallES")]

    # 4. Correlaciones
    story += [PageBreak(), p("3. Relaciones económicas y rezagos", "H1ES"),
              p("Se correlaciona la inflación en t con cada predictor desplazado 0, 1, 3, 6 y 12 meses. La TPM reacciona a la inflación, el dólar puede trasladarse gradualmente a precios y actividad, salarios y precios externos pueden compartir shocks. Por ello, signo y magnitud no son efectos causales."),
              imagen("correlaciones.png", 17.0*cm, 10.0*cm),
              p("Mecanismos y parsimonia", "H2ES"),
              p("Los modelos macro incorporan TPM, Imacec y dólar rezagados dos meses: política monetaria, demanda y costos importados. Desempleo, salarios, commodities y variables estadounidenses completan el diagnóstico de riesgos, pero no se agregan al modelo por la muestra mensual limitada."),
              p("El uso de datos revisados puede elevar asociaciones históricas. La disponibilidad real se aproxima mediante rezagos; no se dispone de un archivo completo de vintages. FRED permite solicitar fechas vintage, pero este proyecto no reconstruye la historia de publicaciones [3].", "SmallES")]

    # 5. Metodología
    stat_rows=[["Serie","ADF p","KPSS p","n"]]+[[r.serie,fmt(r.ADF_p,3),fmt(r.KPSS_p,3),str(r.n)] for r in stat.itertuples()]
    story += [PageBreak(), p("4. Metodología de pronóstico", "H1ES"),
              p("Inflación y transformaciones", "H2ES"),
              p("Se define π(t)=100×[IPC(t)/IPC(t-12)-1]. SQL mensualiza con `AVG` y `GROUP BY`, une las tres tablas, construye un calendario completo y calcula `LAG(1)` y `LAG(12) OVER (PARTITION BY id_serie ORDER BY fecha)`. Así, doce filas equivalen a doce meses y Python no duplica el cálculo."),
              p("Estacionariedad", "H2ES"), tabla(stat_rows,[190,80,80,60]),
              p("ADF contrasta raíz unitaria; KPSS contrasta estacionariedad. Para inflación anual la evidencia es inconcluyente al 5%. ARIMA permite diferenciación; Ridge, Lasso y Elastic Net regularizan tasas y variaciones transformadas."),
              imagen("acf_pacf.png", 16.3*cm, 5.6*cm),
              p("La persistencia y la construcción interanual motivan rezagos 1, 3, 6 y 12. La especificación final no se decide por ACF/PACF sola, sino por calibración temporal.", "SmallES")]

    # 6. Diseño de evaluación
    model_rows=[["Modelo","Especificación / hiperparámetro"]]
    specs={
        "Ingenuo":"π(t) para t+12", "ARIMA":"(1,1,0), iterado 12 pasos",
        "SARIMA":"(1,0,0)x(1,1,0,12)", "Ridge solo IPC":"IPC y rezagos; α=0,1",
        "Ridge macro":"+ TPM, Imacec, dólar t-2; α=100", "Lasso solo IPC":"IPC y rezagos; α=0,001",
        "Lasso macro":"+ TPM, Imacec, dólar t-2; α=1", "Elastic Net macro":"α=1; l1_ratio=0,5",
    }
    for m in met.index: model_rows.append([m,specs[m]])
    story += [PageBreak(), p("5. Diseño de evaluación fuera de muestra", "H1ES"), tabla(model_rows,[145,305]),
              p("Separación temporal", "H2ES"),
              p("La calibración usa ocho orígenes trimestrales entre diciembre de 2019 y septiembre de 2021. Se congelan orden y regularización antes del test. La evaluación usa 36 orígenes noviembre de 2022-octubre de 2025 y objetivos noviembre de 2023-octubre de 2026. Todos los modelos enfrentan las mismas fechas."),
              p("En cada origen t, la regresión directa solo entrena filas s cuyo objetivo s+12 ya es observable en t. StandardScaler se ajusta dentro de cada entrenamiento y la ventana es expansiva. Los predictores macro se rezagan dos meses. El ajuste final usa 166 filas."),
              p("Métricas y límites", "H2ES"),
              p("RMSE y MAE se expresan en puntos porcentuales. R² OOS=1-MSE(modelo)/MSE(ingenuo), no el R² dentro de muestra. Los errores se solapan y la calibración es pequeña. La elección del ganador y la banda usan el mismo test; no hay evaluación independiente posterior.")]

    # 7. Resultados
    metric_rows=[["Modelo","RMSE","MAE","R² OOS"]]+[[m,fmt(r.RMSE,3),fmt(r.MAE,3),fmt(r.R2_OOS,3)] for m,r in met.iterrows()]
    # Se usan nombres de columna explícitos porque algunos contienen espacios.
    block_rows=[["Objetivos","Ingenuo","Ridge macro","Lasso macro","Elastic Net"]]+[
        [f"{r['desde'][:7]} a {r['hasta'][:7]}",fmt(r['Ingenuo'],3),fmt(r['Ridge macro'],3),fmt(r['Lasso macro'],3),fmt(r['Elastic Net macro'],3)] for _,r in sub.iterrows()
    ]
    story += [PageBreak(), p("6. Resultados y robustez", "H1ES"), tabla(metric_rows,[150,90,90,90]),
              p(f"{win} reduce {100*(1-met.loc[win,'RMSE']/met.loc['Ingenuo','RMSE']):.1f}% el RMSE frente al ingenuo y su R² OOS indica {100*met.loc[win,'R2_OOS']:.1f}% menos MSE. Lasso solo IPC y Ridge solo IPC obtienen resultados prácticamente iguales; la ganancia aparece al combinar regularización L1 con predictores macro.".replace(".",",")),
              imagen("rmse.png", 15.8*cm, 6.5*cm),
              p("Sensibilidad por bloques de 12 objetivos", "H2ES"), tabla(block_rows,[150,75,75,75,75],font=6.9),
              p("Lasso macro obtiene el menor RMSE en los dos primeros bloques; Ridge macro es levemente mejor en el último. No se afirma significancia estadística: hay 36 errores solapados y la selección Lasso puede ser sensible a la muestra.", "SmallES")]

    # 8. Proyección y riesgos
    pred_rows=[["Modelo","Octubre 2027"]]+[[m,f"{fmt(v)} %"] for m,v in info["pred"].items()]
    story += [PageBreak(), p("7. Proyección y riesgos", "H1ES"),
              p(f"Desde el IPC conocido de octubre de 2026, {win} proyecta {fmt(forecast)}% en octubre de 2027. Implica una reducción de {fmt(info['latest']['inflacion']['valor']-forecast)} pp, pero permanece {fmt(forecast-3)} pp sobre la meta. Es un punto a 12 meses, no una senda mensual."),
              tabla(pred_rows,[250,150]),
              p(f"Banda empírica central 80%: {fmt(lo)}%-{fmt(hi)}%. Se obtiene sumando al pronóstico los cuantiles 10 y 90 de los 36 errores `observado-pronosticado` de {win}. No es un intervalo probabilístico validado ni garantiza cobertura."),
              p("Riesgos al alza", "H2ES"),
              p("Dólar y costos importados; WTI y alimentos; PPI estadounidense; remuneraciones y persistencia de servicios. En octubre el dólar aumenta 2,97% anual y el WTI 67,63%; son señales de monitoreo, no elasticidades causales."),
              p("Riesgos a la baja", "H2ES"),
              p("Imacec débil, desempleo alto y transmisión rezagada de política monetaria pueden moderar demanda y márgenes. El cobre puede apoyar al peso, aunque su efecto no es mecánico."),
              p("El BCCh mantiene una meta de 3% a dos años y evalúa escenarios alternativos; la comparación con el escenario oficial sirve como referencia, no como criterio de ajuste del modelo [1,2].", "SmallES")]

    # 9. Cierre y referencias
    story += [PageBreak(), p("8. Conclusiones, limitaciones y reproducibilidad", "H1ES"),
              p("Conclusión", "H2ES"),
              p(f"Incorporar variables macroeconómicas mejora la proyección en esta muestra cuando se combina con Lasso. {win} domina RMSE y MAE, y proyecta {fmt(forecast)}%. Sin embargo, el coeficiente final no nulo corresponde solo al Imacec rezagado: el hallazgo es parsimonioso pero puede ser inestable y no es causal."),
              p("Limitaciones", "H2ES"),
              p("Datos revisados sin vintages completos; rezagos de publicación aproximados; solo ocho orígenes de calibración; 36 errores dependientes por solapamiento; selección e intervalo sobre el mismo test; ausencia de inferencia formal de diferencias de precisión."),
              p("Reproducción", "H2ES"),
              p("Crear `.venv`, instalar `requirements.txt`, completar `BCCH_TOKEN` y `FRED_API_KEY` en `.env`, y ejecutar: `python src/carga_db.py --hasta 2026-11-27`; `python src/validar_db.py`; `python src/hito3.py --corte 2026-11-27`; `streamlit run dashboard/app.py`. La base y `.env` están ignorados."),
              p("Referencias", "H2ES"),
              p("[1] Banco Central de Chile. IPoM septiembre 2026. https://www.bcentral.cl/documents/33528/8616225/IPoM%2BSeptiembre%2B2026.pdf/a20e38ef-756a-3eb3-cd3a-a0bd8383e20b"),
              p("[2] Banco Central de Chile. Política monetaria y meta de 3%. https://www.bcentral.cl/areas/politica-monetaria"),
              p("[3] Federal Reserve Bank of St. Louis. FRED API y series observations. https://fred.stlouisfed.org/docs/api/fred/series_observations.html"),
              p("[4] Banco Central de Chile. Documentación API BDE. https://si3.bcentral.cl/estadisticas/Principal1/Web_Services/documentacion.html"),
              p("[5] scikit-learn. Ridge, Lasso y Elastic Net. https://scikit-learn.org/stable/modules/linear_model.html")]

    # 10. Anexo
    story += [PageBreak(), p("Anexo. Contexto macroeconómico", "H1ES"),
              imagen("contexto.png", 17.3*cm, 10.2*cm),
              p("Las tasas se muestran en niveles y los índices/commodities en variación interanual. Las fechas finales difieren por calendario de publicación. Fuente: BCCh y FRED vía SQLite."),
              p("Archivos de respaldo", "H2ES"),
              p("`panel.csv`: transformaciones; `cobertura.csv`: auditoría; `estacionariedad.csv`: pruebas; `correlaciones.csv`: diagnóstico; `calibracion.csv`: rejillas; `backtest.csv`: 36 pronósticos; `metricas.csv` y `metricas_subperiodos.csv`: evaluación; `resumen.json`: proyección y parámetros. Todos se generan con `src/hito3.py`.")]

    doc = SimpleDocTemplate(str(PDF), pagesize=letter, leftMargin=42, rightMargin=42, topMargin=36, bottomMargin=32,
                            title="Inflación en Chile a 12 meses - Hito 3", author="Equipo 06 - UDP")
    doc.build(story, onFirstPage=cabecera, onLaterPages=cabecera)
    print(PDF)


if __name__ == "__main__":
    main()
