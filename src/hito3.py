"""Análisis final desde SQLite. Ejecución: python src/hito3.py --corte 2026-11-27.
Origen t = mes de referencia del último IPC conocido (emisión aproximada día 20 de t+1).
Ejercicio pseudo-OOS con datos revisados; no es un backtest en tiempo real con vintages.
"""
from pathlib import Path
import argparse, sqlite3, json, warnings, ast
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from statsmodels.tsa.arima.model import ARIMA
from statsmodels.tsa.statespace.sarimax import SARIMAX
from statsmodels.tsa.stattools import adfuller,kpss
from statsmodels.graphics.tsaplots import plot_acf,plot_pacf
from statsmodels.tools.sm_exceptions import ConvergenceWarning,InterpolationWarning
from sklearn.linear_model import Ridge, Lasso, ElasticNet
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'resultados'; H=12
CODES={'ipc':'F074.IPC.IND.Z.EP23.C.M','dolar':'F073.TCO.PRE.Z.D','tpm':'F022.TPM.TIN.D001.NO.Z.D','imacec':'F032.IMC.IND.Z.Z.EP18.Z.Z.0.M','desempleo':'F049.DES.TAS.INE9.10.M','salarios':'G049.RMM.V12.INE23.NE.M','wti':'F019.PPB.PRE.41B.M','cobre':'F019.PPB.PRE.100.D','ipc_eeuu':'CPIAUCSL','fed':'FEDFUNDS','ppi_eeuu':'PPIACO','alimentos':'PFOODINDEXM'}
NAMES={'inflacion':'Inflación Chile','tpm':'TPM','imacec':'Imacec','dolar':'Dólar CLP/USD','desempleo':'Desempleo','salarios':'Remuneraciones','wti':'WTI','cobre':'Cobre','ipc_eeuu':'IPC EE.UU.','fed':'Fed Funds','ppi_eeuu':'PPI EE.UU.','alimentos':'Alimentos mundiales'}
BASE=['inflacion']+[f'inf_lag{l}' for l in (1,3,6,12)]
# Tres canales económicos y pocos predictores por la muestra pequeña; rezago conservador.
MACRO=BASE+[f'{v}_lag2' for v in ('tpm','imacec','dolar')]
MODELS=['Ingenuo','ARIMA','SARIMA','Ridge solo IPC','Ridge macro','Lasso solo IPC','Lasso macro','Elastic Net macro']
COLORS=['#89939d','#286f90','#6f55a2','#5d9b9b','#c26a34','#466b8a','#087f70','#b24b68']

def load(corte):
    ultimo=(pd.Timestamp(corte).to_period('M')-1).to_timestamp()
    with sqlite3.connect(f'file:{ROOT / "data/coyuntura.db"}?mode=ro',uri=True) as conn:
        assert conn.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
        assert not conn.execute('PRAGMA foreign_key_check').fetchall()
        coverage=pd.read_sql_query('''SELECT s.id_serie,s.nombre,s.fuente,s.frecuencia,s.unidad,COUNT(o.fecha) filas,COUNT(o.valor) validas,COUNT(o.fecha)-COUNT(o.valor) faltantes,MIN(CASE WHEN o.valor IS NOT NULL THEN o.fecha END) desde,MAX(CASE WHEN o.valor IS NOT NULL THEN o.fecha END) hasta FROM series s LEFT JOIN observaciones o ON s.id_serie=o.id_serie AND o.fecha<=? GROUP BY s.id_serie''',conn,params=[corte])
        assert set(coverage.id_serie)==set(CODES.values()) and (coverage.validas>0).all()
        long=pd.read_sql_query((ROOT/'sql/06_panel_mensual.sql').read_text(),conn,params={'corte':corte,'ultimo_mes':ultimo.strftime('%Y-%m-%d')},parse_dates=['fecha'])
    p={k:long.pivot(index='fecha',columns='id_serie',values=k).rename(columns={v:k for k,v in CODES.items()}).asfreq('MS') for k in ('nivel','var12','var1')}
    df=p['nivel'].copy(); df['inflacion']=p['var12']['ipc'];df['inflacion_mensual']=p['var1']['ipc']
    for v in ('dolar','imacec','wti','cobre','ipc_eeuu','ppi_eeuu','alimentos'): df[v]=p['var12'][v]
    df['brecha_meta']=df.inflacion-3; df['media3_mensual']=df.inflacion_mensual.rolling(3).mean()
    return df,coverage

def regularizado(train,cols,modelo,parametro):
    """Ajusta el escalador dentro de cada entrenamiento temporal."""
    if modelo.startswith('Ridge'):
        estimador=Ridge(alpha=parametro)
    elif modelo.startswith('Lasso'):
        estimador=Lasso(alpha=parametro,max_iter=20000)
    elif modelo.startswith('Elastic Net'):
        alpha,l1_ratio=parametro
        estimador=ElasticNet(alpha=alpha,l1_ratio=l1_ratio,max_iter=20000)
    else:
        raise ValueError(f'Modelo regularizado desconocido: {modelo}')
    return make_pipeline(StandardScaler(),estimador).fit(train[cols],train.y)

def arima(y,order):
    with warnings.catch_warnings():
        warnings.simplefilter('ignore',ConvergenceWarning)
        r=ARIMA(y,order=order).fit(method_kwargs={'maxiter':200})
    if not r.mle_retvals.get('converged',True): raise RuntimeError(f'ARIMA {order} no converge')
    return r

def sarima(y,parametro):
    order,seasonal_order=parametro
    with warnings.catch_warnings():
        warnings.simplefilter('ignore',ConvergenceWarning)
        r=SARIMAX(y,order=order,seasonal_order=seasonal_order,trend='c',
                  enforce_stationarity=False,enforce_invertibility=False).fit(
                      disp=False,maxiter=1000,method='powell')
    if not r.mle_retvals.get('converged',True): raise RuntimeError(f'SARIMA {parametro} no converge')
    return r

def train_at(data,t):
    tr=data.loc[data.index<=t-pd.DateOffset(months=H)]
    assert (tr.index+pd.DateOffset(months=H)<=t).all()
    return tr

def tune(data,y,first):
    # La calibración se congela antes del test; sus objetivos ya se conocen al primer origen.
    origins=[t for t in data.index if t+pd.DateOffset(months=H)<=first and len(train_at(data,t))>=48][-24:][::3]
    assert len(origins)>=4
    rows=[]
    for name,cols in [('Ridge solo IPC',BASE),('Ridge macro',MACRO)]:
        for a in [.1,1,10,100]:
            e=[data.loc[t,'y']-regularizado(train_at(data,t),cols,name,a).predict(data.loc[[t],cols])[0] for t in origins]
            rows.append([name,str(a),np.sqrt(np.mean(np.square(e)))])
    for name,cols in [('Lasso solo IPC',BASE),('Lasso macro',MACRO)]:
        for a in [.001,.01,.1,1,10]:
            e=[data.loc[t,'y']-regularizado(train_at(data,t),cols,name,a).predict(data.loc[[t],cols])[0] for t in origins]
            rows.append([name,str(a),np.sqrt(np.mean(np.square(e)))])
    for a in [.001,.01,.1,1]:
        for l1 in [.2,.5,.8]:
            e=[data.loc[t,'y']-regularizado(train_at(data,t),MACRO,'Elastic Net macro',(a,l1)).predict(data.loc[[t],MACRO])[0] for t in origins]
            rows.append(['Elastic Net macro',str((a,l1)),np.sqrt(np.mean(np.square(e)))])
    for order in [(1,0,0),(2,0,0),(1,0,1),(0,1,1),(1,1,0)]:
        e=[]
        for t in origins:
            try: e.append(data.loc[t,'y']-arima(y.loc[:t],order).forecast(H).iloc[-1])
            except (RuntimeError,ValueError,np.linalg.LinAlgError): e.append(np.inf)
        rows.append(['ARIMA',str(order),np.sqrt(np.mean(np.square(e)))])
    for parametro in [((1,0,0),(1,0,0,12)),((1,0,0),(0,1,1,12)),((1,0,0),(1,1,0,12))]:
        e=[]
        for t in origins:
            try: e.append(data.loc[t,'y']-sarima(y.loc[:t],parametro).forecast(H).iloc[-1])
            except (RuntimeError,ValueError,np.linalg.LinAlgError): e.append(np.inf)
        rows.append(['SARIMA',str(parametro),np.sqrt(np.mean(np.square(e)))])
    s=pd.DataFrame(rows,columns=['modelo','parametro','rmse_calibracion']); best=s.loc[s.groupby('modelo').rmse_calibracion.idxmin()]
    assert np.isfinite(best.rmse_calibracion).all()
    return {r.modelo:ast.literal_eval(r.parametro) for r in best.itertuples()},s,origins

def predict(t,data,feat,y,p):
    tr=train_at(data,t); x=feat.loc[[t]]
    return {
        'Ingenuo':float(y.loc[t]),
        'ARIMA':float(arima(y.loc[:t],p['ARIMA']).forecast(H).iloc[-1]),
        'SARIMA':float(sarima(y.loc[:t],p['SARIMA']).forecast(H).iloc[-1]),
        'Ridge solo IPC':float(regularizado(tr,BASE,'Ridge solo IPC',p['Ridge solo IPC']).predict(x[BASE])[0]),
        'Ridge macro':float(regularizado(tr,MACRO,'Ridge macro',p['Ridge macro']).predict(x[MACRO])[0]),
        'Lasso solo IPC':float(regularizado(tr,BASE,'Lasso solo IPC',p['Lasso solo IPC']).predict(x[BASE])[0]),
        'Lasso macro':float(regularizado(tr,MACRO,'Lasso macro',p['Lasso macro']).predict(x[MACRO])[0]),
        'Elastic Net macro':float(regularizado(tr,MACRO,'Elastic Net macro',p['Elastic Net macro']).predict(x[MACRO])[0]),
    },len(tr)

def main(corte):
    OUT.mkdir(exist_ok=True); df,cov=load(corte); y=df.inflacion.dropna().asfreq('MS');assert y.notna().all()
    feat=df.copy()
    for l in (1,3,6,12): feat[f'inf_lag{l}']=y.shift(l)
    for v in ('tpm','imacec','dolar'): feat[f'{v}_lag2']=df[v].shift(2)
    feat['y']=df.inflacion.shift(-H); data=feat.dropna(subset=MACRO+['y']); origins=data.index[-36:];assert len(origins)==36
    p,s,cal=tune(data,y,origins[0]); print('Parámetros',p,flush=True)
    rows=[]
    for t in origins:
        pred,n=predict(t,data,feat,y,p);rows.append({'origen':t,'fecha_objetivo':t+pd.DateOffset(months=H),'observado':data.loc[t,'y'],'n_train':n,**pred})
    bt=pd.DataFrame(rows).set_index('fecha_objetivo');mse0=((bt.observado-bt.Ingenuo)**2).mean()
    met=pd.DataFrame([{'modelo':m,'RMSE':np.sqrt(((bt.observado-bt[m])**2).mean()),'MAE':(bt.observado-bt[m]).abs().mean(),'R2_OOS':1-((bt.observado-bt[m])**2).mean()/mse0} for m in MODELS]).set_index('modelo')
    winner=met.RMSE.idxmin();t=feat.dropna(subset=MACRO).index[-1];assert t==y.index[-1];pred,n=predict(t,data,feat,y,p)
    # Banda descriptiva basada en cuantiles de errores OOS; no cobertura garantizada.
    q=np.quantile(bt.observado-bt[winner],[.1,.9]); interval=[pred[winner]+q[0],pred[winner]+q[1]]
    coeficientes={}
    if winner in ('Ridge solo IPC','Lasso solo IPC'):
        cols=BASE
    elif winner in ('Ridge macro','Lasso macro','Elastic Net macro'):
        cols=MACRO
    else:
        cols=[]
    if cols:
        ajuste_final=regularizado(train_at(data,t),cols,winner,p[winner])
        coeficientes={c:float(v) for c,v in zip(cols,ajuste_final[-1].coef_)}
    rel=pd.DataFrame({v:{l:y.corr(df[v].shift(l)) for l in (0,1,3,6,12)} for v in NAMES if v!='inflacion'}).T
    stationary=[]
    for v in ['inflacion','ipc','tpm','imacec','dolar']:
        z=df.loc[:origins[0]-pd.DateOffset(months=1),v].dropna()
        with warnings.catch_warnings():
            warnings.simplefilter('ignore',InterpolationWarning);stationary.append([v,adfuller(z,autolag='AIC')[1],kpss(z,regression='c',nlags='auto')[1],len(z)])
    stat=pd.DataFrame(stationary,columns=['serie','ADF_p','KPSS_p','n'])
    latest={v:{'fecha':str(df[v].last_valid_index().date()),'valor':float(df[v].dropna().iloc[-1])} for v in NAMES}
    info={'corte':corte,'origen':str(t.date()),'objetivo':str((t+pd.DateOffset(months=H)).date()),'winner':winner,'pred':pred,'intervalo_empirico_80':interval,'params':p,'coeficientes_estandarizados_ganador':coeficientes,'cal_inicio':str(cal[0].date()),'cal_fin':str(cal[-1].date()),'eval_inicio':str(bt.index[0].date()),'eval_fin':str(bt.index[-1].date()),'origen_eval_inicio':str(origins[0].date()),'origen_eval_fin':str(origins[-1].date()),'train_final':n,'n_cal':len(cal),'latest':latest,'pico':float(y.max()),'pico_fecha':str(y.idxmax().date()),'inflacion_mensual':float(df.inflacion_mensual.dropna().iloc[-1]),'brecha_meta':float(df.brecha_meta.dropna().iloc[-1]),'media3_mensual':float(df.media3_mensual.dropna().iloc[-1]),'filas':int(cov.filas.sum()),'faltantes':int(cov.faltantes.sum())}
    for name,obj in [('panel',df),('cobertura',cov),('backtest',bt),('metricas',met),('calibracion',s),('correlaciones',rel),('estacionariedad',stat)]:obj.to_csv(OUT/f'{name}.csv',index=name not in ['cobertura','calibracion','estacionariedad'])
    subperiodos(bt).to_csv(OUT/'metricas_subperiodos.csv',index=False)
    (OUT/'resumen.json').write_text(json.dumps(info,ensure_ascii=False,indent=2));draw(df,bt,met,info,rel,y,origins[0]);print(met.round(3));print(json.dumps(info,ensure_ascii=False,indent=2))

def subperiodos(bt):
    # Tres bloques de 12 objetivos consecutivos, descriptivos, sin reoptimizar.
    filas=[]
    for i in range(0,len(bt),12):
        b=bt.iloc[i:i+12]
        filas.append({'desde':str(b.index[0].date()),'hasta':str(b.index[-1].date()),'n':len(b),**{m:float(np.sqrt(((b.observado-b[m])**2).mean())) for m in MODELS}})
    return pd.DataFrame(filas)

def fmt(x, n=2):
    return f'{x:.{n}f}'.replace('.', ',')

def draw(df,bt,met,info,rel,y,first):
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.titleweight':'bold','axes.grid':True,'grid.alpha':.18})
    navy='#183449';teal='#087f70';red='#c26a34';target=pd.Timestamp(info['objetivo']);origin=pd.Timestamp(info['origen']);winner=info['winner'];proj=info['pred'][winner]
    def save(fig,name):fig.savefig(OUT/name,dpi=170,bbox_inches='tight',facecolor='white');plt.close(fig)
    fig,axs=plt.subplots(2,2,figsize=(13,8));fig.subplots_adjust(top=.76,hspace=.43,wspace=.31,bottom=.10)
    fig.text(.09,.965,'CHILE  /  MONITOR DE INFLACIÓN',fontsize=22,fontweight='bold',color=navy);fig.text(.09,.915,f"UDP · Equipo 06  |  Corte {info['corte']}  |  IPC interanual · 12 meses",fontsize=11,color='#526575')
    for x,value,label in zip([.09,.34,.59,.81],[fmt(info["latest"]["inflacion"]["valor"])+" %", ("+" if info["brecha_meta"]>=0 else "")+fmt(info["brecha_meta"])+" pp",fmt(proj)+" %",fmt(met.loc[winner,"RMSE"])+" pp"],['Último IPC interanual','Brecha con meta 3%',f'Proyección {target:%m/%Y}','RMSE fuera de muestra']):fig.text(x,.86,value,fontsize=22,fontweight='bold',color=teal);fig.text(x,.827,label,fontsize=9,color=navy)
    ax=axs[0,0];ax.plot(y,color=navy,lw=1.9);ax.axhline(3,color=teal,ls='--',label='Meta 3%');ax.scatter(origin,y.loc[origin],color=red,zorder=5);ax.set(title='01  Inflación histórica',ylabel='% interanual');ax.legend(frameon=False)
    ax=axs[0,1];ax.plot(df.inflacion_mensual.tail(60),color='#9bb1bf',lw=1,label='Variación mensual');ax.plot(df.media3_mensual.tail(60),color=teal,lw=2,label='Media móvil 3 meses');ax.axhline(0,color=navy,lw=.7);ax.set(title='02  Presión de precios de corto plazo',ylabel='% mensual');ax.legend(frameon=False,fontsize=8)
    ax=axs[1,0];ax.plot(bt.index,bt.observado,color=navy,lw=2,label='Observado')
    for m,c in zip(MODELS,COLORS):ax.plot(bt.index,bt[m],color=c,lw=1.2,label=m)
    ax.set(title='03  Backtest a 12 meses',ylabel='% interanual');ax.legend(frameon=False,fontsize=7,ncol=2)
    ax=axs[1,1];ax.plot(y.tail(36),color=navy,lw=1.7,label='Observado');ax.axhline(3,color=teal,ls=':',label='Meta');ax.scatter(target,info['pred']['Ingenuo'],marker='D',color=COLORS[0],label='Ingenuo');lo,hi=info['intervalo_empirico_80'];ax.vlines(target,lo,hi,color=red,lw=2);ax.scatter(target,proj,color=red,zorder=4,label=winner);ax.set(title='04  Proyección puntual e incertidumbre',ylabel='% interanual');ax.legend(frameon=False,fontsize=8)
    for ax in axs[1,:]:
        ax.xaxis.set_major_locator(mdates.MonthLocator(interval=6));ax.xaxis.set_major_formatter(mdates.DateFormatter('%m/%Y'));ax.tick_params(axis='x',labelsize=9)
    axs[1,1].xaxis.set_major_locator(mdates.YearLocator());axs[1,1].xaxis.set_major_formatter(mdates.DateFormatter('%Y'));axs[1,1].set_xlim(right=target+pd.DateOffset(months=2))
    fig.text(.09,.025,'Fuente: BCCh y FRED vía SQLite. Banda empírica 10–90% de errores OOS; no garantiza cobertura.',fontsize=9,color='#526575');save(fig,'dashboard.png')
    fig,axs=plt.subplots(3,4,figsize=(14,8))
    for ax,(v,name) in zip(axs.flat,NAMES.items()):
        z=df[v].dropna();ax.plot(z,color=teal,lw=1.5);ax.set_title(f'{name} | {fmt(z.iloc[-1])} %',fontsize=10);ax.set_ylabel('% de fuerza laboral' if v=='desempleo' else ('% anual' if v in ('tpm','fed') else '% interanual'));ax.tick_params(axis='x',labelsize=8);ax.xaxis.set_major_locator(mdates.YearLocator(4));ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
    fig.suptitle('Contexto macroeconómico · 12 series transformadas',fontweight='bold',color=navy);fig.tight_layout();save(fig,'contexto.png')
    fig,ax=plt.subplots(figsize=(9,4));ax.barh(met.index,met.RMSE,color=[teal if m==winner else '#a8b8c3' for m in met.index]);ax.invert_yaxis();ax.set(xlabel='RMSE (puntos porcentuales)',title='Comparación de errores fuera de muestra')
    for i,v in enumerate(met.RMSE):ax.text(v+.035,i,fmt(v),va='center')
    ax.set_xlim(0,met.RMSE.max()*1.22);save(fig,'rmse.png')
    fig,ax=plt.subplots(figsize=(9,5));im=ax.imshow(rel.values,cmap='RdBu_r',vmin=-1,vmax=1,aspect='auto');ax.set_xticks(range(len(rel.columns)),rel.columns);ax.set_yticks(range(len(rel)),[NAMES[v] for v in rel.index]);ax.set_xlabel('Rezago del predictor (meses)');ax.set_title('Correlación con inflación interanual')
    for i in range(len(rel)):
        for j in range(len(rel.columns)):ax.text(j,i,fmt(rel.iloc[i,j]),ha='center',va='center',fontsize=8,color='white' if abs(rel.iloc[i,j])>.6 else 'black')
    fig.colorbar(im,ax=ax,shrink=.8);save(fig,'correlaciones.png')
    fig,axs=plt.subplots(1,2,figsize=(10,3.5));z=y.loc[:first-pd.DateOffset(months=1)];plot_acf(z,lags=24,ax=axs[0]);plot_pacf(z,lags=24,ax=axs[1],method='ywm');fig.tight_layout();save(fig,'acf_pacf.png')

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--corte',default='2026-11-27');main(parser.parse_args().corte)
