from nbtool import build
M, C = "md", "code"
cells = [
(M, """# 02 · TU Delft — Power electronic packages (tesis de prognostics y gestión térmica)

**Dataset (4TU.ResearchData):** datos de la tesis *Prognostics and Thermal Management of Power Electronic Packages*, organizados por capítulo:

| Capítulo | Contenido | Archivos |
|---|---|---|
| 2 | Zth vs. ciclos térmicos a −55 °C y +150 °C | 2 xlsx |
| 3 | Impedancia térmica y resistencia eléctrica vs. ciclos para 4 materiales (A–D) | 8 xlsx |
| 5 | Curvas de impedancia térmica transitoria Zth(t): Ag sinterizada (3 espesores BLT), epoxy, SAC | 10 mat |
| 7 | Temperatura de unión con enfriamiento microfluídico vs. potencia | 2 xlsx |

> Gráficas interactivas (zoom, hover, clic en leyenda). Los hallazgos se verificaron contra los números impresos en cada celda."""),
(C, """import numpy as np, pandas as pd, scipy.io as sio
import plotly.express as px, plotly.graph_objects as go
from plotly.subplots import make_subplots
from scipy import stats
pd.options.display.float_format = '{:,.3f}'.format
px.defaults.template = 'plotly_white'
D = '../datasets/TU_Delft_Power_Electronic_Packages/'
def xl(name): return pd.read_excel(D + name, header=None)"""),
(M, """## Capítulo 2 · Zth frente a ciclos térmicos (−55 °C vs. +150 °C)
Cada archivo trae el número de ciclo y Zth(t) medida a una temperatura de referencia. Se busca la tendencia de degradación con una regresión lineal y su intervalo de confianza."""),
(C, """ch2 = {}
for lab, f in [('150 °C', 'Chapter_2 - Zth data at 150degC.xlsx'), ('−55 °C', 'Chapter_2 - Zth data at minus55degC.xlsx')]:
    d = xl(f).T.iloc[1:].astype(float); d.columns = ['cycle', 'Zth']; ch2[lab] = d.reset_index(drop=True)
rows = []; fig = go.Figure(); colr = {'150 °C': '#d62728', '−55 °C': '#1f77b4'}
for lab, d in ch2.items():
    r = stats.linregress(d.cycle, d.Zth)
    z0, z1 = d.Zth.iloc[:20].mean(), d.Zth.iloc[-20:].mean()
    rows.append(dict(T=lab, puntos=len(d), ciclo_max=d.cycle.max(), Zth_ini=z0, Zth_fin=z1, cambio_pct=100*(z1/z0-1),
                     pendiente_por_1000c=r.slope*1000, p_valor=r.pvalue, R2=r.rvalue**2))
    fig.add_scatter(x=d.cycle, y=d.Zth, mode='markers', marker=dict(size=4, color=colr[lab]), opacity=.5, name=lab)
    fig.add_scatter(x=d.cycle, y=d.Zth.rolling(20, center=True).mean(), line=dict(color=colr[lab], width=3), name=lab + ' (media móvil 20)')
fig.update_layout(title='Zth vs. ciclos térmicos', xaxis_title='Ciclos térmicos', yaxis_title='Zth [K/W]', height=480)
fig.show(); pd.DataFrame(rows).set_index('T')"""),
(M, """## Capítulo 3 · Comparación de 4 materiales
### 3.1 Impedancia térmica durante 1000 ciclos
Se suaviza con media móvil (ventana 25) y se comparan los primeros y últimos 100 ciclos con un test de Welch."""),
(C, """imp = {}
for m in 'ABCD':
    d = xl(f'Chapter_3 - Material-{m}_Impedance_Lifetime_data.xlsx').T.iloc[1:].astype(float); d.columns = ['cycle', 'Z']
    imp[m] = d.reset_index(drop=True)
MC = dict(zip('ABCD', px.colors.qualitative.D3))
fig = go.Figure(); rows = []
for m, d in imp.items():
    fig.add_scatter(x=d.cycle, y=d.Z.rolling(25, center=True).mean(), name=f'Material {m}', line=dict(color=MC[m], width=2.5))
    a, b = d.Z.iloc[:100], d.Z.iloc[-100:]
    t = stats.ttest_ind(a, b, equal_var=False)
    rows.append(dict(material=m, ciclos=len(d), Z_ini=a.mean(), Z_fin=b.mean(), cambio_pct=100*(b.mean()/a.mean()-1), ruido_sd=d.Z.diff().std()/np.sqrt(2), p_welch=t.pvalue))
fig.update_layout(title='Impedancia térmica (media móvil 25)', xaxis_title='Ciclos térmicos', yaxis_title='Z [K/W]', height=470, hovermode='x unified')
fig.show(); pd.DataFrame(rows).set_index('material')"""),
(M, """### 3.2 Resistencia eléctrica por muestra
Según el readme, un **0** indica muestra fallada *o* medición omitida; se tratan como faltantes (NaN) y se cuentan aparte. Se normaliza cada muestra respecto a su valor a 0 ciclos."""),
(C, """el = []
for m in 'ABCD':
    d = xl(f'Chapter_3 - Material-{m}_Electrical_Lifetime_data.xlsx')
    d.columns = ['sample', 0, 100, 200, 500, 1000]
    d = d.iloc[1:].melt('sample', var_name='ciclos', value_name='R')
    d['R'] = pd.to_numeric(d.R); d['material'] = m; el.append(d)
el = pd.concat(el); el['zero'] = el.R == 0; el.loc[el.zero, 'R'] = np.nan
el['R_n'] = el.R / el.groupby(['material', 'sample']).R.transform('first')
print('Ceros (fallo u omisión) por material y ciclos:'); display(el.pivot_table(index='material', columns='ciclos', values='zero', aggfunc='sum'))
A = el[el.material == 'A'].pivot(index='sample', columns='ciclos', values='R')
print('Muestras de A con filas idénticas:', [(i, j) for i in A.index for j in A.index if i < j and A.loc[i].equals(A.loc[j])])"""),
(C, """fig = px.box(el.dropna(subset=['R_n']), x='ciclos', y='R_n', color='material', points='all', color_discrete_map=MC,
             hover_data=['sample'], title='Resistencia eléctrica normalizada (R / R0) por material')
fig.update_xaxes(type='category'); fig.update_layout(height=520, boxmode='group'); fig.show()
fig = px.line(el.dropna(subset=['R_n']), x='ciclos', y='R_n', color='material', line_group='sample', markers=True,
              color_discrete_map=MC, hover_data=['sample'], title='Trayectorias por muestra')
fig.update_layout(height=480); fig.show()
el.dropna(subset=['R_n']).query('ciclos == 1000').groupby('material').R_n.agg(['count', 'median', 'min', 'max'])"""),
(M, """**Lectura:** a 1000 ciclos la mediana de R/R0 es 1.05 (A), 1.07 (B), 1.06 (C) y 1.76 (D). D se degrada fuertemente y con gran dispersión entre muestras (máx. ×4.2). En B aparecen ceros (4 de 10 muestras a 1000 ciclos). Cuidado con A: dos muestras tienen datos duplicados (celda anterior), así que el n efectivo es menor."""),
(M, """## Capítulo 5 · Impedancia térmica transitoria Zth(t)
Cada curva tiene hasta 6.5 M puntos (dt ≈ 15 µs, 100 s). Se remuestrea en escala logarítmica para graficar y se estima la Zth estacionaria como la media del último 1 % de la curva. Los valores negativos iniciales son offset de medición."""),
(C, """names = {'Ag - 33um BLT': 'Ag33um', 'Ag - 55um BLT': 'Ag55um', 'Ag - 98um BLT': 'Ag98um', 'SAC': 'SAC', 'Epoxy': 'epoxy'}
Z = {}
for lab, k in names.items():
    x = sio.loadmat(D + f'Chapter_5 - Zth Xdata of {lab}.mat')[k + '_X'].ravel()
    y = sio.loadmat(D + f'Chapter_5 - Zth Ydata of {lab}.mat')[k + '_Y'].ravel()
    Z[lab] = (x, y)
def logres(x, y, n=1500):
    idx = np.unique(np.geomspace(1, len(x) - 1, n).astype(int))
    return x[idx], y[idx]
rows = []; fig = go.Figure()
for lab, (x, y) in Z.items():
    xs, ys = logres(x, y); n1 = max(len(y)//100, 1)
    rows.append(dict(muestra=lab, puntos=len(x), t_max_s=x[-1], Zth_estacionaria=y[-n1:].mean(), ruido_final_sd=y[-n1:].std()))
    fig.add_scatter(x=xs, y=ys, name=lab, mode='lines')
fig.update_xaxes(type='log', title='t [s]'); fig.update_yaxes(title='Zth [K/W]')
fig.update_layout(title='Zth(t) por material de unión', height=500, hovermode='x unified'); fig.show()
st = pd.DataFrame(rows).set_index('muestra'); st"""),
(M, """### Derivada dZth/d(ln t)
Los picos de esta derivada corresponden a las constantes de tiempo de las distintas capas del paquete (die-attach, cobre, base…); desplazamientos o amplitudes distintas entre materiales señalan diferencias en la capa de unión. Se calcula sobre una malla log-uniforme y se suaviza."""),
(C, """g = np.geomspace(1e-4, 100, 800); fig = go.Figure()
for lab, (x, y) in Z.items():
    ys = np.interp(np.log(g), np.log(x[1:]), pd.Series(y[1:]).rolling(max(len(y)//20000, 1), min_periods=1).mean().values)
    d = np.gradient(ys, np.log(g)); d = pd.Series(d).rolling(15, center=True, min_periods=1).mean()
    fig.add_scatter(x=g, y=d, name=lab)
fig.update_xaxes(type='log', title='t [s]'); fig.update_yaxes(title='dZth / d ln t [K/W]')
fig.update_layout(title='Espectro de constantes de tiempo (aprox.)', height=470, hovermode='x unified'); fig.show()"""),
(C, """ag = st.loc[[i for i in st.index if i.startswith('Ag')]].copy(); ag['BLT_um'] = [33, 55, 98]
r = stats.linregress(ag.BLT_um, ag.Zth_estacionaria)
fig = px.scatter(ag, x='BLT_um', y='Zth_estacionaria', title=f'Zth estacionaria vs. espesor de línea de unión (Ag sinterizada) · pendiente = {r.slope:.3f} K/W por µm, ordenada = {r.intercept:.2f} K/W')
fig.update_traces(marker_size=11); fig.add_scatter(x=ag.BLT_um, y=r.intercept + r.slope*ag.BLT_um, mode='lines', name='ajuste lineal'); fig.update_layout(height=400); fig.show()"""),
(M, """**Lectura:** la Zth estacionaria de Ag crece con el espesor de unión (33 → 55 → 98 µm: 0.86 → 1.70 → 2.56 K/W), y el epoxy (4.10 K/W) es el peor conductor frente al SAC (1.07 K/W). Ojo: con solo 3 espesores la regresión tiene 1 grado de libertad residual y no es concluyente por sí sola; además la ordenada en el origen no es ~0, así que parte del aumento no es atribuible solo al espesor (otras capas / montaje de cada muestra)."""),
(M, """## Capítulo 7 · Temperatura de unión con enfriamiento microfluídico
Tj vs. potencia de entrada para una muestra de referencia, la misma sobre heatsink y tres caudales microfluídicos. Los "−" del xlsx son puntos no medidos (se convierten a NaN). La pendiente local ΔTj/ΔP da una resistencia térmica efectiva."""),
(C, """tj = xl('Chapter_7 - Junction_temperature_measurements.xlsx').T
tj.columns = ['P_W'] + [c.replace('Junction temperature - ', '').replace(' [degC]', '') for c in tj.iloc[0, 1:]]
tj = tj.iloc[1:].apply(pd.to_numeric, errors='coerce').reset_index(drop=True)
long = tj.melt('P_W', var_name='configuración', value_name='Tj').dropna()
fig = px.line(long, x='P_W', y='Tj', color='configuración', markers=True, title='Tj vs. potencia de entrada')
fig.add_hline(y=150, line_dash='dash', annotation_text='Tj = 150 °C (referencia)')
fig.update_layout(height=500, xaxis_title='Potencia [W]', yaxis_title='Tj [°C]'); fig.show()
# potencia máxima por debajo de 150 °C (interpolación lineal)
lim = {c: (np.interp(150, g.Tj, g.P_W) if g.Tj.max() > 150 else np.nan) for c, g in long.groupby('configuración')}
rth = {c: stats.linregress(g.P_W, g.Tj).slope for c, g in long.groupby('configuración')}
pd.DataFrame({'P_max a Tj=150°C [W]': lim, 'Rth_efectiva (pendiente lineal) [K/W]': rth, 'P_max medida [W]': long.groupby('configuración').P_W.max()})"""),
(C, """w = xl('Chapter_7 - Water_temperature_measurements.xlsx').T
w = w.dropna(axis=1, how='all'); w.columns = ['P_W'] + [str(c).replace('Delta water (water in - water out) temperature - Microfluidic - ', '') for c in w.iloc[0, 1:]]
w = w.iloc[1:].apply(pd.to_numeric, errors='coerce'); wl = w.melt('P_W', var_name='caudal', value_name='dT_agua').dropna()
fig = px.line(wl, x='P_W', y='dT_agua', color='caudal', markers=True, title='Δ temperatura del agua (entrada − salida) vs. potencia')
fig.update_layout(height=420, yaxis_title='ΔT agua [°C]'); fig.show()"""),
(M, """**Lectura:** a potencias bajas (≤ 4 W) la muestra de referencia sin refrigeración es incluso comparable o mejor que el microfluídico, pero se vuelve inviable pronto: llega a 150 °C con ≈ 7.2 W (Tj = 255 °C a 10.6 W). Heatsink y microfluídico admiten ≈ 13–15.5 W bajo 150 °C. El microfluídico a 100 µl/s (13.3 W) apenas supera al heatsink (13.0 W); a mayor caudal mejora (15.0 W a 150 µl/s, 15.5 W a 200 µl/s) y la Rth efectiva baja de 13.7 a 10.6 K/W. Los rangos de potencia medidos difieren por configuración, así que la comparación a >12 W descansa en pocos puntos."""),
(M, """## Modelos de degradación (Cap. 2 y 3)
Solo los capítulos 2 y 3 tienen evolución con los ciclos; el cap. 5 (Zth(t) por material) y el 7 (refrigeración) no, así que no sirven para predecir degradación.

### A · Pronóstico de la impedancia térmica
Para cada una de las 6 series (cap. 2: 2 temperaturas; cap. 3: materiales A–D) se entrena con el primer 70 % de los ciclos y se predice el 30 % final **solo a partir del nº de ciclo**. Es un pronóstico de tendencia: modelos lineal, polinomial de grado 2 y *random forest*, frente a la persistencia (repetir el promedio de los últimos 20 puntos). Errores en % de la impedancia inicial (primeros 20 puntos); "error final" es el sesgo en el último ciclo."""),
(C, """from sklearn.linear_model import LinearRegression, Ridge, LogisticRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler, PolynomialFeatures
from sklearn.model_selection import LeaveOneOut, cross_val_predict
from sklearn.metrics import mean_absolute_error, r2_score, roc_auc_score, f1_score, balanced_accuracy_score
series = {f'Cap2 {k}': d.rename(columns={'Zth': 'Z'}) for k, d in ch2.items()} | {f'Cap3 Material {m}': d for m, d in imp.items()}
FM = {'Persistencia': None, 'Lineal': lambda: LinearRegression(),
      'Polinomial g2': lambda: make_pipeline(PolynomialFeatures(2), StandardScaler(), Ridge(1e-3)),
      'RandomForest': lambda: RandomForestRegressor(200, min_samples_leaf=5, random_state=0)}
rows, preds = [], {}
for sn, d in series.items():
    d = d.sort_values('cycle'); z0 = d.Z.iloc[:20].mean(); n = int(len(d) * .7); tr, ts = d.iloc[:n], d.iloc[n:]
    for mn, mk in FM.items():
        p = np.full(len(ts), tr.Z.iloc[-20:].mean()) if mk is None else mk().fit(tr[['cycle']], tr.Z).predict(ts[['cycle']])
        preds[(sn, mn)] = (ts.cycle.values, p)
        rows.append(dict(serie=sn, modelo=mn, MAE_pct=100*mean_absolute_error(ts.Z, p)/z0, RMSE_pct=100*np.sqrt(np.mean((ts.Z - p)**2))/z0,
                         error_final_pct=100*(p[-1] - ts.Z.iloc[-20:].mean())/z0))
fc = pd.DataFrame(rows)
print('MAE (% de la impedancia inicial) en el 30 % final:'); display(fc.pivot_table(index='serie', columns='modelo', values='MAE_pct', sort=False).round(2))
print('Promedio de las 6 series:'); display(fc.groupby('modelo', sort=False)[['MAE_pct', 'RMSE_pct']].mean().assign(error_final_abs_pct=fc.assign(e=fc.error_final_pct.abs()).groupby('modelo', sort=False).e.mean()).round(2).sort_values('MAE_pct'))"""),
(C, """fig = make_subplots(rows=2, cols=3, subplot_titles=list(series))
for i, (sn, d) in enumerate(series.items()):
    r, c = divmod(i, 3); d = d.sort_values('cycle')
    fig.add_scatter(x=d.cycle, y=d.Z.rolling(15, center=True, min_periods=1).mean(), line=dict(color='black', width=1.5), name='real (media móvil)', legendgroup='real', showlegend=i == 0, row=r+1, col=c+1)
    for mn, col in [('Lineal', '#1f77b4'), ('Polinomial g2', '#d62728'), ('RandomForest', '#2ca02c')]:
        x, p = preds[(sn, mn)]; fig.add_scatter(x=x, y=p, line=dict(color=col, width=2), name=mn, legendgroup=mn, showlegend=i == 0, row=r+1, col=c+1)
fig.update_layout(height=640, title='Pronóstico del 30 % final (entrenado con el 70 % inicial)'); fig.show()"""),
(M, """### B · Alerta temprana con la resistencia eléctrica (cap. 3)
¿Se puede saber, con las primeras mediciones de una muestra, cuánto habrá subido su resistencia a 1000 ciclos? Cada fila es una muestra (se quitan las filas duplicadas del Material A y las muestras con ceros/faltantes). **Objetivo:** R/R0 a 1000 ciclos (regresión) y "degradada" = R/R0 ≥ 1.10 (clasificación). Validación *leave-one-out* sobre las muestras; con tan pocas muestras las métricas tienen mucha incertidumbre."""),
(C, """wide = el.pivot(index=['material', 'sample'], columns='ciclos', values='R_n')
wide = wide[~wide.duplicated()].rename(columns=lambda c: f'R{c}').drop(columns='R0').dropna().reset_index()
wide['degradada'] = (wide.R1000 >= 1.10).astype(int)
for m in 'ABCD': wide['m' + m] = (wide.material == m).astype(int)
print(f'{len(wide)} muestras · por material: {wide.groupby("material").size().to_dict()} · degradadas: {wide.groupby("material").degradada.sum().to_dict()}')
FE = {'Solo material (one-hot)': ['mA', 'mB', 'mC', 'mD'], 'R temprana (≤200 ciclos)': ['R100', 'R200'],
      'R hasta 500 ciclos': ['R100', 'R200', 'R500'], 'Material + R(≤200)': ['mA', 'mB', 'mC', 'mD', 'R100', 'R200']}
FR = {'Ridge': lambda: make_pipeline(StandardScaler(), Ridge(1.0)), 'RandomForest': lambda: RandomForestRegressor(300, min_samples_leaf=2, random_state=0)}
rows = [dict(variables='Baseline: media global', modelo='—', MAE=mean_absolute_error(wide.R1000, np.full(len(wide), wide.R1000.mean())), R2=0.0, AUC=np.nan, F1=np.nan, Bal_acc=np.nan)]
for fs, cols in FE.items():
    pc = cross_val_predict(make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, class_weight='balanced')), wide[cols], wide.degradada, cv=LeaveOneOut(), method='predict_proba')[:, 1]
    for mn, mk in FR.items():
        p = cross_val_predict(mk(), wide[cols], wide.R1000, cv=LeaveOneOut())
        rows.append(dict(variables=fs, modelo=mn, MAE=mean_absolute_error(wide.R1000, p), R2=r2_score(wide.R1000, p),
                         AUC=roc_auc_score(wide.degradada, pc), F1=f1_score(wide.degradada, pc > .5), Bal_acc=balanced_accuracy_score(wide.degradada, pc > .5)))
print('Regresión de R/R0 a 1000 ciclos (MAE, R²) y clasificación "degradada" con regresión logística (AUC, F1, Bal_acc; mismas variables). LOO:')
pd.DataFrame(rows).set_index(['variables', 'modelo']).round(3)"""),
(M, """**Lectura:** **A (pronóstico).** En promedio la tendencia lineal apenas mejora la persistencia (MAE 3.2 % vs 3.4 % de la impedancia inicial). La ganancia es clara solo en el cap. 2, donde la degradación es limpia y casi lineal (0.8 % vs 1.5–2.3 %). En el Material D todos los modelos fallan (MAE > 10 %, polinomial g2 16.9 %) porque su degradación no sigue una tendencia estable, y el *random forest* se comporta como la persistencia porque no extrapola fuera del rango de entrenamiento.

**B (alerta temprana, 34 muestras, 13 degradadas).** Solo conocer el material ya da AUC 0.82 (D concentra 9 de las 13 degradadas). La resistencia a ≤ 200 ciclos *por sí sola* no predice nada (R² < 0, AUC 0.61): los cambios iniciales son ruido. Con la medición a 500 ciclos, Ridge llega a MAE 0.16 y R² 0.62 (baseline 0.36), y material + R(≤ 200) da AUC 0.94 y F1 0.80. Con n = 34 estas métricas tienen mucha incertidumbre; las filas Ridge y RandomForest comparten las métricas de clasificación porque ese modelo es el mismo (regresión logística)."""),
(M, """## Conclusiones
* **Cap. 2:** Zth crece con los ciclos en ambas temperaturas: +7.8 % a −55 °C (R² 0.89) y +2.8 % a +150 °C (R² 0.58) en 436 ciclos; la degradación es más marcada y más lineal a baja temperatura.
* **Cap. 3:** el material **D** es el único con degradación clara, tanto eléctrica (mediana ×1.76 a 1000 ciclos, hasta ×4.2) como térmica (+24.9 % en impedancia). A es estable; B (+2.6 %) y C (+1.3 %) cambian poco, aunque estadísticamente significativo (Welch p < 0.001) por tener 1000 puntos.
* **Cap. 5:** Ag sinterizada de 33 µm (0.86 K/W) < SAC (1.07) < Ag 55 µm (1.70) < Ag 98 µm (2.56) < epoxy (4.10): el espesor BLT pesa tanto como el material.
* **Cap. 7:** frente a la referencia (7.2 W a 150 °C), heatsink y microfluídico duplican la potencia admisible (≈ 13–15.5 W); el caudal alto da la mejor Rth efectiva.
* **Modelos:** el pronóstico de tendencia por nº de ciclo mejora poco la persistencia en promedio (MAE 3.2 % vs 3.4 %), con ganancia clara solo en el cap. 2 (≈ 0.8 %) y fallos en el material D (> 10 %). Para alerta temprana con la resistencia eléctrica (34 muestras), material + R(≤ 200 ciclos) alcanza AUC 0.94 y F1 0.80 (leave-one-out), pero R temprana sola no predice (R² < 0).
* **Limitaciones:** muestras pequeñas (3–11 por material), ceros ambiguos (fallo vs. omisión), filas duplicadas en Material A, y solo 3 espesores BLT."""),
]
cells.insert(1, ("md", open("glossary.md").read()))
build("02_TU_Delft_packages.ipynb", cells)
