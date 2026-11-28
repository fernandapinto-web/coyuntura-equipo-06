"""Genera una versión alternativa PDF de la defensa (11 láminas, 15 minutos). No sobrescribe el PDF final exportado del PPTX."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'resultados'
PDF=ROOT/'Presentacion_Hito3_Equipo06_alternativa.pdf'
PAGE=(13.333*inch,7.5*inch)
FONT_DIR=Path(matplotlib.get_data_path())/'fonts'/'ttf'
pdfmetrics.registerFont(TTFont('DV',FONT_DIR/'DejaVuSans.ttf'))
pdfmetrics.registerFont(TTFont('DV-Bold',FONT_DIR/'DejaVuSans-Bold.ttf'))
NAVY=colors.HexColor('#183449');TEAL=colors.HexColor('#087f70');ORANGE=colors.HexColor('#c26a34');LIGHT=colors.HexColor('#edf3f5');MID=colors.HexColor('#526575')

S=getSampleStyleSheet()
S.add(ParagraphStyle(name='DeckTitle',fontName='DV-Bold',fontSize=31,leading=35,textColor=NAVY,spaceAfter=12))
S.add(ParagraphStyle(name='SlideTitle',fontName='DV-Bold',fontSize=23,leading=28,textColor=NAVY,spaceAfter=10))
S.add(ParagraphStyle(name='BodyD',fontName='DV',fontSize=13,leading=17,textColor=NAVY,spaceAfter=7))
S.add(ParagraphStyle(name='SmallD',fontName='DV',fontSize=9.5,leading=12,textColor=MID))
S.add(ParagraphStyle(name='Eyebrow',fontName='DV-Bold',fontSize=9,leading=11,textColor=TEAL,spaceAfter=7))
S.add(ParagraphStyle(name='Metric',fontName='DV-Bold',fontSize=25,leading=28,textColor=TEAL,alignment=TA_CENTER))
S.add(ParagraphStyle(name='HeadD',fontName='DV-Bold',fontSize=10,leading=12,textColor=colors.white))

def p(x,style='BodyD'):return Paragraph(x,S[style])
def fmt(x,n=2):return f'{x:.{n}f}'.replace('.',',')
def img(name,w,h):
    x=Image(str(OUT/name),width=w,height=h);x.hAlign='CENTER';return x
def table(rows,widths,header=True,font=10):
    data=[]
    for i,row in enumerate(rows):data.append([p(str(v),'HeadD' if header and i==0 else 'SmallD') for v in row])
    t=Table(data,colWidths=widths,repeatRows=1 if header else 0,hAlign='LEFT')
    cmds=[('VALIGN',(0,0),(-1,-1),'MIDDLE'),('GRID',(0,0),(-1,-1),.3,colors.HexColor('#ccd6dc')),('LEFTPADDING',(0,0),(-1,-1),6),('RIGHTPADDING',(0,0),(-1,-1),6),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5)]
    if header:cmds += [('BACKGROUND',(0,0),(-1,0),NAVY)]
    for i in range(1 if header else 0,len(rows)):
        if i%2==0:cmds.append(('BACKGROUND',(0,i),(-1,i),LIGHT))
    t.setStyle(TableStyle(cmds));return t

def footer(canvas,doc):
    canvas.saveState();canvas.setFillColor(MID);canvas.setFont('DV',7.5)
    canvas.drawString(38,16,'UDP / CIENCIA DE DATOS PARA ECONOMÍA / EQUIPO 06')
    canvas.drawCentredString(PAGE[0]/2,16,'Corte 27/11/2026  ·  BCCh y FRED')
    canvas.drawRightString(PAGE[0]-38,16,f'{doc.page:02d}')
    canvas.restoreState()

def slide(story,title,number):
    # Un solo bloque evita que el motor de paginación separe o superponga
    # el rótulo de sección y el título cuando la lámina queda ajustada.
    story.append(Paragraph(
        f'<font name="DV-Bold" size="9" color="#087f70">{number:02d}  /  HITO 3</font><br/>{title}',
        S['SlideTitle'],
    ))

def main():
    info=json.loads((OUT/'resumen.json').read_text(encoding='utf-8'))
    met=pd.read_csv(OUT/'metricas.csv',index_col=0);sub=pd.read_csv(OUT/'metricas_subperiodos.csv');win=info['winner'];lo,hi=info['intervalo_empirico_80']
    story=[]
    # 1
    story += [Spacer(1,25),p('UDP / CIENCIA DE DATOS PARA ECONOMÍA / EQUIPO 06','Eyebrow'),p('Inflación en Chile a 12 meses','DeckTitle'),p('¿Las variables macroeconómicas mejoran la proyección frente a la historia de la inflación?','BodyD'),Spacer(1,18),
              table([['IPC octubre 2026','Proyección octubre 2027','RMSE Lasso macro'],['4,52%','4,23%','1,140 pp']],[250,250,250]),Spacer(1,16),
              p('Respuesta: sí en esta muestra cuando la regularización L1 selecciona predictores macro; no es evidencia causal ni garantía fuera del período.'),Spacer(1,20),p('Fernanda Pinto Morales · Diego Elvenberg Contreras · Jorge López Sanhueza','SmallD'),PageBreak()]
    # 2
    slide(story,'Doce series oficiales sostienen un pipeline auditable',2)
    story += [table([['Fuentes','Base','SQL','Salida'],['8 BCCh + 4 FRED','19.324 filas','3 tablas relacionadas','CSV, PNG, dashboard'],['Corte 27/11/2026','5.567 NULL','JOIN + GROUP BY','Informe y defensa'],['Token / API key','0 duplicados','LAG + PARTITION BY','Todo reproducible']],[190]*4),Spacer(1,18),p('API -> SQLite -> SQL -> Python -> Streamlit', 'Metric'),p('La base solo se actualiza si responden las 12 series. .env y data/*.db están excluidos de Git. Los NULL no se convierten en cero.','BodyD'),PageBreak()]
    #3
    slide(story,'La inflación bajó desde 2022, pero sigue sobre la meta',3)
    story += [img('dashboard.png',9.8*inch,5.35*inch),PageBreak()]
    #4
    slide(story,'Debilidad interna y presiones de costos conviven',4)
    story += [table([['Indicador','Último dato','Lectura'],['TPM','4,50% (oct.)','canal monetario'],['Imacec','-0,06% anual (sep.)','actividad débil'],['Desempleo','9,98% (oct.)','demanda laboral'],['Dólar','+2,97% anual (oct.)','costos importados'],['Remuneraciones','+7,74% anual (sep.)','costos y demanda'],['WTI','+67,63% anual (oct.)','riesgo externo']],[220,210,300]),Spacer(1,10),p('Correlación no es causalidad: la TPM también responde a la inflación y varias series comparten shocks.','BodyD'),PageBreak()]
    #5
    slide(story,'Transformaciones y rezagos reducen comparaciones engañosas',5)
    story += [table([['Decisión','Implementación'],['Objetivo','IPC interanual = 100 × (IPC(t)/IPC(t−12) − 1)'],['Frecuencia','diarias a promedio mensual; calendario completo'],['Disponibilidad','TPM, Imacec y dólar rezagados dos meses'],['Diagnóstico','ADF/KPSS y ACF/PACF antes del test'],['Interpretación','mecanismos económicos, no efectos causales']],[250,500]),Spacer(1,12),p('ADF no rechaza raíz unitaria para inflación anual; KPSS no rechaza estacionariedad al 5%. La evidencia es inconcluyente.','BodyD'),PageBreak()]
    #6
    slide(story,'Ocho modelos enfrentan exactamente los mismos 36 objetivos',6)
    rows=[['Modelo','Especificación','Parámetro']]
    specs={'Ingenuo':('π(t)','-'),'ARIMA':('(1,1,0)','orden'),'SARIMA':('(1,0,0)x(1,1,0,12)','orden'),'Ridge solo IPC':('IPC + rezagos','α=0,1'),'Ridge macro':('+ TPM, Imacec, dólar','α=100'),'Lasso solo IPC':('IPC + rezagos','α=0,001'),'Lasso macro':('+ TPM, Imacec, dólar','α=1'),'Elastic Net macro':('+ TPM, Imacec, dólar','α=1; l1=0,5')}
    rows += [[m,*specs[m]] for m in met.index]
    story += [table(rows,[200,350,180]),Spacer(1,8),p('Lasso y Elastic Net se incorporan porque su calibración temporal sí aportó valor; SARIMA se conserva como comparación aunque rindió mal en test.','BodyD'),PageBreak()]
    #7
    slide(story,'La ventana expansiva respeta cuándo el objetivo ya era observable',7)
    story += [table([['Etapa','Fechas','Regla'],['Calibración','8 orígenes: dic. 2019-sep. 2021','elige orden y penalización'],['Evaluación','36 orígenes: nov. 2022-oct. 2025','objetivos nov. 2023-oct. 2026'],['Proyección','origen oct. 2026','objetivo oct. 2027']],[190,270,310]),Spacer(1,22),p('Para cada origen t, solo se entrena con filas s cuyo objetivo s+12 ya se conoce en t. StandardScaler se ajusta dentro de cada entrenamiento.','Metric'),Spacer(1,14),p('Limitación: pseudo-OOS con datos revisados; no hay vintages completos ni calendario exacto de publicación. Los errores a 12 meses se solapan.','BodyD'),PageBreak()]
    #8
    slide(story,'Lasso macro domina RMSE y MAE en el período común',8)
    story += [img('rmse.png',7.2*inch,3.5*inch),table([['Modelo','RMSE','MAE','R² OOS']]+[[m,fmt(r.RMSE,3),fmt(r.MAE,3),fmt(r.R2_OOS,3)] for m,r in met.sort_values('RMSE').head(4).iterrows()],[230,130,130,130]),Spacer(1,7),p('RMSE 1,140 · MAE 0,759 · 89,2% menos MSE que el ingenuo. No hay test independiente posterior a la selección.','BodyD'),PageBreak()]
    #9
    slide(story,'Lasso lidera dos de tres bloques, con cautela',9)
    block=[['Objetivos','Ingenuo','Ridge macro','Lasso macro','Elastic Net']]+[[f"{r['desde'][:7]} a {r['hasta'][:7]}",fmt(r['Ingenuo'],3),fmt(r['Ridge macro'],3),fmt(r['Lasso macro'],3),fmt(r['Elastic Net macro'],3)] for _,r in sub.iterrows()]
    story += [table(block,[210,130,140,140,140]),Spacer(1,24),p('Lasso macro tiene el menor RMSE en los dos primeros bloques; Ridge macro es levemente mejor en el último. Con 36 errores solapados no afirmamos significancia estadística.','Metric'),Spacer(1,14),p('En el ajuste final, Lasso deja distinto de cero solo el coeficiente estandarizado del Imacec rezagado. Es parsimonia predictiva, no causalidad.','BodyD'),PageBreak()]
    #10
    slide(story,'Escenario base: moderación parcial, no convergencia completa',10)
    story += [table([['Octubre 2026','Octubre 2027','Meta BCCh'],['4,52%',f"{fmt(info['pred'][win])}%",'3,00%']],[250]*3),Spacer(1,18),p(f'Banda empírica 80%: {fmt(lo)}%-{fmt(hi)}%','Metric'),Spacer(1,10),table([['Riesgos al alza','Riesgos a la baja'],['Dólar, energía y precios externos','Actividad débil y desempleo'],['Remuneraciones y persistencia','Transmisión monetaria'],['Shocks no observados','Fortalecimiento del peso']],[375,375]),Spacer(1,8),p('La banda usa cuantiles de errores OOS; es descriptiva y no garantiza cobertura.','SmallD'),PageBreak()]
    #11
    slide(story,'La evidencia favorece variables macro, con límites explícitos',11)
    story += [table([['Conclusión','Límite / siguiente paso'],['Lasso macro mejora RMSE y MAE','validar en un test independiente'],['Proyección 4,23%','construir vintages y fechas reales'],['Imacec queda como único coeficiente','estudiar estabilidad de selección'],['Dashboard conectado a SQLite','monitorear cada nueva publicación']],[360,390]),Spacer(1,22),p('El rigor del proceso importa más que acertar un punto: benchmark, disponibilidad temporal, trazabilidad y cautela causal.','Metric'),Spacer(1,16),p('Repositorio reproducible · python src/hito3.py --corte 2026-11-27 · streamlit run dashboard/app.py','SmallD')]

    doc=SimpleDocTemplate(str(PDF),pagesize=PAGE,leftMargin=38,rightMargin=38,topMargin=30,bottomMargin=28,title='Inflación en Chile a 12 meses - Defensa Hito 3',author='Equipo 06 - UDP')
    doc.build(story,onFirstPage=footer,onLaterPages=footer)
    print(PDF)

if __name__=='__main__':main()
