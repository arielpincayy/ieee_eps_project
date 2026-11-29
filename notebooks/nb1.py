from nbtool import build
M, C = "md", "code"
cells = [
(M, """# 01 · IGBT Si bajo power-cycling acelerado (CORA / UPC)

**Dataset:** 3 módulos Semikron SKM50GB12T4 (DUT1–3) ciclados hasta el fallo. Corriente 35 A, ton = 6 s / toff = 2 s (ciclo de 8 s), temperatura ambiente 20–23 °C. DUT2 fue **pre-degradado** cortando 1 de 6 bond wires.

**Variables:** `Vce`, `Ic` (muestreo 50 Hz), `Tj`, `Tc`, `Tamb` (2 Hz) y derivadas `Pce`, `Rth_jc`.

**Preguntas que responde este notebook**
1. ¿Cuánto duró cada dispositivo y cuánto se degradó?
2. ¿Qué indicadores (Rth_jc, Vce_on, ΔTj) siguen la degradación y cuál lo hace antes?
3. ¿Es posible estimar el fin de vida (RUL) con un umbral de Rth?

> Las gráficas son interactivas (zoom, hover, clic en la leyenda para ocultar series)."""),
(C, """import numpy as np, pandas as pd, scipy.io as sio
import plotly.express as px, plotly.graph_objects as go
from plotly.subplots import make_subplots
pd.options.display.float_format = '{:,.3f}'.format
px.defaults.template = 'plotly_white'
COL = {'DUT1': '#1f77b4', 'DUT2': '#d62728', 'DUT3': '#2ca02c'}
D = '../datasets/'
CYCLE = 8.0  # s (6 s ON + 2 s OFF)

def load(name):
    m = sio.loadmat(D + name + '.mat', squeeze_me=True, struct_as_record=False)[name]
    return m.Electric, m.Thermal

def per_cycle(name):
    \"\"\"Reduce ~7M muestras a una fila por ciclo de potencia.\"\"\"
    E, T = load(name)
    ce = (E.E_time // CYCLE).astype(int); on = E.Ic > 17.5
    n = ce.max() + 1
    cnt = np.bincount(ce[on], minlength=n)
    ok = on & (E.Vce > 0) & (E.Vce < 4)     # 4.0 V = saturación del osciloscopio
    c2 = np.bincount(ce[ok], minlength=n)
    vce = np.bincount(ce[ok], E.Vce[ok], n) / np.where(c2 == 0, np.nan, c2)
    ic = np.bincount(ce[on], E.Ic[on], n) / np.where(cnt == 0, np.nan, cnt)
    df = pd.DataFrame({'cycle': np.arange(n), 'Vce_on': vce, 'Ic_on': ic})
    tc = (T.T_time // CYCLE).astype(int)
    g = pd.DataFrame({'c': tc, 'Tj': T.Tj, 'Tc': T.Tc, 'Tamb': T.Tamb, 'Rth': T.Rth_jc}).groupby('c')
    th = pd.DataFrame({'Tj_max': g.Tj.max(), 'Tj_min': g.Tj.min(), 'Tc_mean': g.Tc.mean(),
                       'Tamb': g.Tamb.mean(), 'Rth_jc': g.Rth.mean()})
    df = df.merge(th, left_on='cycle', right_index=True, how='left')
    df['dTj'] = df.Tj_max - df.Tj_min
    df['t_h'] = df.cycle * CYCLE / 3600
    df['DUT'] = name
    return df

cyc = pd.concat([per_cycle(n) for n in COL], ignore_index=True)
print(cyc.groupby('DUT').size().rename('ciclos'))
cyc.head()"""),
(M, """## 1 · Resumen por dispositivo
Se comparan los valores al inicio y al final de vida (mediana de los primeros / últimos 100 ciclos, para no depender de un punto ruidoso)."""),
(C, """def edge(s, k=100): return s.dropna().iloc[:k].median(), s.dropna().iloc[-k:].median()
rows = []
for n, d in cyc.groupby('DUT'):
    r0, r1 = edge(d.Rth_jc); v0, v1 = edge(d.Vce_on); t0, t1 = edge(d.Tj_max)
    rows.append(dict(DUT=n, ciclos=len(d), horas=d.t_h.max(), Rth0=r0, Rth_fin=r1, dRth_pct=100*(r1/r0-1),
                     Vce0=v0, Vce_fin=v1, dVce_pct=100*(v1/v0-1), Tjmax0=t0, Tjmax_fin=t1))
summary = pd.DataFrame(rows).set_index('DUT'); summary"""),
(M, """## 2 · Evolución de la resistencia térmica Rth,j-c
Es el indicador clásico de degradación de la capa de die-attach / solder: un aumento de Rth,j-c indica delaminación o fatiga. Use el *range slider* inferior para hacer zoom."""),
(C, """fig = go.Figure()
for n, d in cyc.groupby('DUT'):
    fig.add_scatter(x=d.cycle, y=d.Rth_jc, name=n, line=dict(color=COL[n], width=1.5))
fig.update_layout(title='Rth,j-c por ciclo', xaxis_title='Ciclo de potencia', yaxis_title='Rth,j-c [K/W]',
                  xaxis_rangeslider_visible=True, height=480, hovermode='x unified')
fig.show()"""),
(M, """**Lectura:** Rth,j-c crece de forma monótona en los tres dispositivos (+19 % a +28 % hasta el fallo; ver tabla §1). La curva no es lineal: suele acelerarse hacia el final, típico de la propagación de grietas en la soldadura. Los DUTs tienen duraciones muy distintas (50, 41 y 35 h)."""),
(C, """fig = make_subplots(rows=2, cols=2, shared_xaxes=True, vertical_spacing=.08,
                    subplot_titles=('Tj máx [°C]', 'ΔTj = Tj máx − Tj mín [K]', 'Tc media [°C]', 'Vce en conducción [V]'))
for n, d in cyc.groupby('DUT'):
    for (r, c), y in zip([(1,1),(1,2),(2,1),(2,2)], ['Tj_max', 'dTj', 'Tc_mean', 'Vce_on']):
        fig.add_scatter(x=d.cycle, y=d[y], name=n, legendgroup=n, showlegend=(y == 'Tj_max'),
                        line=dict(color=COL[n], width=1), row=r, col=c)
fig.update_layout(height=650, title='Indicadores eléctricos y térmicos por ciclo', hovermode='x unified')
fig.update_xaxes(title_text='Ciclo', row=2)
fig.show()"""),
(M, """## 3 · Vida normalizada
Para comparar dispositivos con vidas distintas se normaliza el eje x a *fracción de vida* (0 = inicio, 1 = fallo) y el indicador respecto a su valor inicial. Si las curvas colapsan, un único modelo de degradación podría servir para los tres."""),
(C, """cyc['life'] = cyc.groupby('DUT').cycle.transform(lambda c: c / c.max())
for k in ['Rth_jc', 'Vce_on', 'Tj_max']:
    cyc[k + '_n'] = cyc.groupby('DUT')[k].transform(lambda s: s / s.dropna().iloc[:100].median())
fig = make_subplots(rows=1, cols=3, subplot_titles=('Rth,j-c / Rth0', 'Vce_on / Vce0', 'Tj máx / Tj0'), shared_xaxes=True)
for n, d in cyc.groupby('DUT'):
    for i, k in enumerate(['Rth_jc_n', 'Vce_on_n', 'Tj_max_n'], 1):
        fig.add_scatter(x=d.life, y=d[k], name=n, legendgroup=n, showlegend=i == 1, line=dict(color=COL[n], width=1), row=1, col=i)
fig.update_layout(height=430, title='Degradación vs. fracción de vida', hovermode='x unified')
fig.update_xaxes(title_text='Fracción de vida')
fig.show()"""),
(M, """## 4 · Zoom a la forma de onda: inicio vs. fin de vida
Se superpone un ciclo completo (Ic, Vce) al inicio y justo antes del fallo para ver la deriva de Vce a corriente constante."""),
(C, """def wave(name, cyc_idx):
    E, _ = load(name)
    m = (E.E_time >= cyc_idx*CYCLE) & (E.E_time < (cyc_idx+1)*CYCLE)
    return E.E_time[m] - cyc_idx*CYCLE, E.Vce[m], E.Ic[m]
fig = make_subplots(rows=1, cols=2, subplot_titles=('Vce [V]', 'Ic [A]'))
for n in COL:
    last = int(cyc[(cyc.DUT == n)].Vce_on.dropna().index[-1] - cyc[cyc.DUT == n].index[0]) - 20
    for lab, idx, dash in [('inicio', 50, 'solid'), ('final', last, 'dot')]:
        t, v, i = wave(n, idx)
        fig.add_scatter(x=t, y=v, name=f'{n} {lab}', legendgroup=n + lab, line=dict(color=COL[n], dash=dash), row=1, col=1)
        fig.add_scatter(x=t, y=i, name=f'{n} {lab}', legendgroup=n + lab, showlegend=False, line=dict(color=COL[n], dash=dash), row=1, col=2)
fig.update_xaxes(title_text='t en el ciclo [s]'); fig.update_layout(height=450); fig.show()"""),
(M, """## 5 · ¿Qué indicador se correlaciona mejor con la degradación?
Correlación de Spearman (robusta a no-linealidad) entre los indicadores, calculada por dispositivo sobre los ciclos válidos."""),
(C, """ind = ['Rth_jc', 'Vce_on', 'Tj_max', 'dTj', 'Tc_mean', 'Tamb']
corr = {n: d[ind + ['cycle']].dropna().corr('spearman')['cycle'].drop('cycle') for n, d in cyc.groupby('DUT')}
corr = pd.DataFrame(corr)
fig = px.imshow(corr.T, text_auto='.2f', color_continuous_scale='RdBu_r', zmin=-1, zmax=1, aspect='auto',
                title='Spearman: indicador vs. número de ciclo (monotonía)')
fig.update_layout(height=320); fig.show()"""),
(M, """Valores cercanos a ±1 indican tendencia monótona (buen candidato a *health indicator*). `Tamb` sirve de control: debe ser ≈ 0 y no explicar la degradación."""),
(M, """## 6 · Estimación de RUL con umbral de Rth
Criterio habitual (p. ej. AQG 324): fin de vida cuando Rth,j-c aumenta ≥ 20 % respecto al valor inicial. Se ajusta un modelo exponencial a los ciclos tempranos (primer 50 % de la vida) y se extrapola, simulando una predicción *online*."""),
(C, """from scipy.optimize import curve_fit
TH = 1.20
def f(x, a, b, c): return a + b*np.exp(c*x)
res = []; fig = go.Figure()
for n, d in cyc.groupby('DUT'):
    d = d.dropna(subset=['Rth_jc_n']); x = d.cycle.values; y = d.Rth_jc_n.values
    t_th = x[np.argmax(y >= TH)] if (y >= TH).any() else np.nan     # cruce real
    for frac, dash in [(.5, 'dash'), (.75, 'dot')]:
        k = x <= x.max()*frac
        try:
            p, _ = curve_fit(f, x[k], y[k], p0=[1, .01, 1/x.max()*3], maxfev=20000)
            xx = np.arange(x.max()*1.1); yy = f(xx, *p); pred = xx[np.argmax(yy >= TH)] if (yy >= TH).any() else np.nan
            fig.add_scatter(x=xx, y=yy, name=f'{n} ajuste {int(frac*100)}%', line=dict(color=COL[n], dash=dash))
        except RuntimeError: pred = np.nan
        res.append(dict(DUT=n, datos_usados=f'{int(frac*100)}%', ciclo_umbral_real=t_th, ciclo_umbral_pred=pred,
                        ciclo_fallo=x.max(), error_ciclos=pred - t_th))
    fig.add_scatter(x=x, y=y, name=n, line=dict(color=COL[n], width=1), opacity=.6)
fig.add_hline(y=TH, line_dash='dash', annotation_text='+20 % Rth')
fig.update_layout(title='Ajuste exponencial y extrapolación al umbral', xaxis_title='Ciclo', yaxis_title='Rth / Rth0', height=500)
fig.show(); pd.DataFrame(res)"""),
(M, """## 7 · Modelos de degradación (validación leave-one-DUT-out)
Con solo 3 dispositivos, cada modelo se entrena con 2 DUT y se evalúa en el tercero (3 *folds*), para medir generalización a un dispositivo nunca visto.

**Features (causales, solo usan el pasado):** mediana móvil de 300 ciclos de cada indicador **en valor absoluto** (Rth,j-c, Vce_on, Tj máx, ΔTj, Tc) y su variación respecto a la ventana anterior. Se submuestrea 1 de cada 25 ciclos. Se usan valores absolutos porque los tres DUT terminan con valores casi iguales (Rth,j-c ≈ 0.98–1.02 K/W, Tj máx ≈ 227–229 °C, Vce_on ≈ 2.42–2.46 V) aunque el cambio relativo difiera (+19 % a +28 % en Rth): el fallo se parece más a "llegar a un valor" que a "subir un porcentaje".

**Tareas**
* **Vida consumida** (regresión, 0 = nuevo, 1 = fallo): estado de salud. Referencia: *ciclo actual / vida media de los DUT de entrenamiento* (solo usa la edad).
* **RUL derivada:** a partir de la vida consumida estimada *p* en el ciclo *c*, RUL = c·(1−*p*)/*p*. Se evalúa donde la vida real ≥ 30 % (con *p* muy pequeña la fórmula explota). Referencia: *vida media − ciclo actual*.
* **Alarma** (clasificación): ¿el dispositivo está en el último 25 % de su vida?

**Conjuntos de variables:** Rth,j-c · eléctrico (Vce_on) · térmico (Tj máx, ΔTj, Tc) · combinados."""),
(C, """from sklearn.linear_model import Ridge, LogisticRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_absolute_error, r2_score, roc_auc_score, f1_score, balanced_accuracy_score
W = 300
def feats(d):
    d = d.sort_values('cycle').copy()
    for k in ['Rth_jc', 'Vce_on', 'Tj_max', 'dTj', 'Tc_mean']:
        s = d[k].rolling(W, min_periods=W//2).median(); d[k + '_s'] = s; d[k + '_d'] = s - s.shift(W)
    d['rul'] = d.cycle.max() - d.cycle
    return d
ds = pd.concat([feats(d) for _, d in cyc.groupby('DUT')]).dropna(subset=['Rth_jc_d']).iloc[::25].reset_index(drop=True)
ds['tarde'] = (ds.life >= .75).astype(int)
FS = {'Solo edad (nº de ciclo)': ['cycle'],
      'Rth,j-c': ['Rth_jc_s', 'Rth_jc_d'],
      'Eléctrico (Vce_on)': ['Vce_on_s', 'Vce_on_d'],
      'Térmico (Tj, ΔTj, Tc)': ['Tj_max_s', 'Tj_max_d', 'dTj_s', 'Tc_mean_s'],
      'Rth + Vce_on': ['Rth_jc_s', 'Rth_jc_d', 'Vce_on_s', 'Vce_on_d']}
FS['Todos'] = list(dict.fromkeys(sum([v for k, v in FS.items() if k != 'Solo edad (nº de ciclo)'], [])))
REG = {'Ridge': lambda: make_pipeline(StandardScaler(), Ridge(1.0)),
       'RandomForest': lambda: RandomForestRegressor(200, min_samples_leaf=20, random_state=0, n_jobs=-1)}
res, pred = [], {}
def score(variables, modelo, te, ts, p):
    m = ts.life >= .3; rul = ts.cycle * (1 - p) / p
    res.append(dict(variables=variables, modelo=modelo, DUT=te, MAE_vida=mean_absolute_error(ts.life, p), R2_vida=r2_score(ts.life, p),
                    MAE_RUL_ciclos=mean_absolute_error(ts.rul[m], rul[m])))
    return rul
for te in COL:
    tr, ts = ds[ds.DUT != te], ds[ds.DUT == te]
    score('Baseline: ciclo / vida media', '—', te, ts, np.clip(ts.cycle / tr.groupby('DUT').cycle.max().mean(), .05, 1))
    for fs, cols in FS.items():
        for mn, mk in REG.items():
            p = np.clip(mk().fit(tr[cols], tr.life).predict(ts[cols]), .05, 1); rul = score(fs, mn, te, ts, p)
            pred[(fs, mn, te)] = (ts.cycle.values, ts.rul.values, rul.values)
res = pd.DataFrame(res)
print('Vida consumida y RUL derivada — promedio de los 3 folds (1 ciclo = 8 s; RUL evaluada con vida real ≥ 30 %):')
display(res.groupby(['variables', 'modelo'], sort=False)[['MAE_vida', 'R2_vida', 'MAE_RUL_ciclos']].mean().round(3).sort_values('MAE_vida'))
print('MAE de vida consumida por DUT de test:')
display(res.pivot_table(index=['variables', 'modelo'], columns='DUT', values='MAE_vida', sort=False).round(3))"""),
(C, """best = res[res.modelo != '—'].groupby(['variables', 'modelo']).MAE_vida.mean().idxmin()
fig = make_subplots(rows=1, cols=3, subplot_titles=[f'Test: {n}' for n in COL], shared_yaxes=True)
for i, n in enumerate(COL, 1):
    c, y, p = pred[(*best, n)]; k = c >= .3 * c.max()
    fig.add_scatter(x=c[k], y=y[k], name='RUL real', legendgroup='r', showlegend=i == 1, line=dict(color='black'), row=1, col=i)
    fig.add_scatter(x=c[k], y=p[k], name='RUL derivada', legendgroup='p', showlegend=i == 1, line=dict(color='#1f77b4'), row=1, col=i)
fig.update_xaxes(title_text='Ciclo'); fig.update_yaxes(title_text='RUL [ciclos]', col=1)
fig.update_layout(height=420, title=f'Mejor modelo: {best[1]} con {best[0]}'); fig.show()"""),
(C, """cl = []
for fs, cols in FS.items():
    for te in COL:
        tr, ts = ds[ds.DUT != te], ds[ds.DUT == te]
        m = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, class_weight='balanced')).fit(tr[cols], tr.tarde)
        pr = m.predict_proba(ts[cols])[:, 1]
        cl.append(dict(variables=fs, DUT=te, AUC=roc_auc_score(ts.tarde, pr), F1=f1_score(ts.tarde, pr > .5), Bal_acc=balanced_accuracy_score(ts.tarde, pr > .5)))
cl = pd.DataFrame(cl)
print('Alarma "último 25 % de vida" (regresión logística) — promedio de los 3 folds:')
display(cl.groupby('variables', sort=False)[['AUC', 'F1', 'Bal_acc']].mean().round(3))
print('F1 por DUT de test:'); display(cl.pivot_table(index='variables', columns='DUT', values='F1', sort=False).round(3))"""),
(M, """**Lectura:** el planteamiento anterior (predecir los ciclos restantes directamente) era demasiado exigente: los tres DUT viven 35, 41 y 50 h, y esa dispersión entre dispositivos idénticos es un piso de error que 3 unidades no permiten eliminar. Predecir la **vida consumida** (estado de salud) da métricas razonables. El mejor modelo usa las variables térmicas (Tj máx, ΔTj, Tc): error medio de 0.069 (≈ 7 % de la vida) con R² = 0.91, frente a 0.085 y R² = 0.84 de la referencia por edad (*ciclo / vida media*). La RUL derivada baja de 3 240 a ≈ 2 480 ciclos (≈ 5.5 h) de error; es una mejora real pero modesta.

Rth,j-c (0.12–0.14) y Vce_on (0.19) **no superan** a la edad: la referencia es fuerte porque las vidas son parecidas, y esos indicadores se comportan distinto en cada DUT (en DUT2, con un bond wire cortado, Vce_on sube de otra forma y el error llega a 0.28). Para la **alarma** (último 25 % de vida) las variables térmicas dan F1 = 0.86 y precisión balanceada = 0.90, frente a 0.69 y 0.82 de la edad (Rth,j-c: 0.76 y 0.85). El AUC ≈ 0.99 de casi todos los conjuntos es engañoso: los indicadores crecen de forma monótona, así que cualquier variable ordena bien los ciclos de un mismo dispositivo (con *solo edad* es 1.0 por construcción); conviene mirar F1 y la precisión balanceada. Un ajuste dentro del propio DUT, como la extrapolación de Rth del §6, tiene errores comparables o menores (570–2 200 ciclos), porque no necesita generalizar entre dispositivos."""),
(M, """## 8 · Series de tiempo
Hasta aquí cada punto se trataba por separado (una ventana de 300 ciclos). Aquí se usa la **historia** del indicador de dos maneras. No hay `statsmodels` ni `torch` instalados, así que se usa `scikit-learn` y `scipy`.

**A · Ventana de historia como entrada.** Cada muestra es la secuencia de las últimas 10 mediciones suavizadas, separadas 100 ciclos (≈ 900 ciclos de historia), más el cambio dentro de la ventana. Modelos: Ridge, perceptrón multicapa (MLP) y random forest; leave-one-DUT-out, mismo objetivo (vida consumida) que el §7.

**B · Pronóstico del indicador hasta un umbral.** En cuatro puntos de corte (50, 60, 70 y 80 % de la vida) se ajusta la tendencia de **la serie del propio DUT** (lineal, cuadrática o exponencial), se extrapola y se toma como fallo el primer ciclo en que cruza el valor final típico de los otros dos DUT (umbral aprendido sin ver el DUT de test). Error = ciclo de fallo predicho − real. Referencia: predecir la vida media de los otros dos DUT."""),
(C, """from sklearn.neural_network import MLPRegressor
from scipy.optimize import curve_fit
L, ST = 10, 4
def seqs(d, cols):
    d = d.sort_values('cycle'); s = d[cols].rolling(W, min_periods=W//2).median().iloc[::25].reset_index(drop=True)
    cy = d.cycle.values[::25]; life = cy / d.cycle.max(); X, ix = [], []
    for i in range((L-1)*ST, len(s)):
        w = s.iloc[i-(L-1)*ST:i+1:ST].values
        if not np.isnan(w).any(): X.append(np.r_[w.ravel(), w[-1] - w[0]]); ix.append(i)
    return np.array(X), life[ix], cy[ix]
SQ = {'Rth,j-c': ['Rth_jc'], 'Tj máx': ['Tj_max'], 'Térmico (Tj, ΔTj, Tc)': ['Tj_max', 'dTj', 'Tc_mean'], 'Todos': ['Rth_jc', 'Vce_on', 'Tj_max', 'dTj', 'Tc_mean']}
SM = {'Ridge': lambda: make_pipeline(StandardScaler(), Ridge(10.0)),
      'MLP': lambda: make_pipeline(StandardScaler(), MLPRegressor(hidden_layer_sizes=(32, 16), alpha=1e-2, max_iter=800, early_stopping=True, random_state=0)),
      'RandomForest': lambda: RandomForestRegressor(200, min_samples_leaf=20, random_state=0, n_jobs=-1)}
rows = []
def sc(v, m, te, y, c, p):
    k = y >= .3; rows.append(dict(variables=v, modelo=m, DUT=te, MAE_vida=mean_absolute_error(y, p), R2_vida=r2_score(y, p),
                                  MAE_RUL_ciclos=mean_absolute_error(c[k]*(1/y[k] - 1), c[k]*(1/p[k] - 1))))
for nm, cols in SQ.items():
    sq = {n: seqs(d, cols) for n, d in cyc.groupby('DUT')}
    for mn, mk in SM.items():
        for te in sq:
            Xtr = np.vstack([sq[n][0] for n in sq if n != te]); ytr = np.concatenate([sq[n][1] for n in sq if n != te]); X, y, c = sq[te]
            sc(nm, mn, te, y, c, np.clip(mk().fit(Xtr, ytr).predict(X), .05, 1))
for te in sq:
    ml = np.mean([cyc[cyc.DUT == n].cycle.max() for n in sq if n != te]); X, y, c = sq[te]; sc('Baseline: ciclo / vida media', '—', te, y, c, np.clip(c / ml, .05, 1))
rs = pd.DataFrame(rows)
print('A · Ventana de historia — promedio de los 3 folds (RUL evaluada con vida real ≥ 30 %):')
display(rs.groupby(['variables', 'modelo'], sort=False)[['MAE_vida', 'R2_vida', 'MAE_RUL_ciclos']].mean().round(3).sort_values('MAE_vida'))
print('MAE de vida consumida por DUT de test (mejores configuraciones):')
display(rs.pivot_table(index=['variables', 'modelo'], columns='DUT', values='MAE_vida', sort=False).round(3).loc[lambda t: t.mean(axis=1) < .1])"""),
(C, """np.seterr(over='ignore')
def ajuste(kind, x, y, xx):
    s_ = x.max(); xs, xxs = x / s_, xx / s_
    if kind == 'Lineal': return np.polyval(np.polyfit(xs, y, 1), xxs)
    if kind == 'Cuadrática': return np.polyval(np.polyfit(xs, y, 2), xxs)
    f_ = lambda t, a, b, c: a + b*np.exp(c*t)
    p_, _ = curve_fit(f_, xs, y, p0=[y[0], .01, 3], maxfev=20000); return f_(xxs, *p_)
SER = {n: {k: (d.sort_values('cycle').cycle.values[::25], d.sort_values('cycle')[k].rolling(W, min_periods=W//2).median().values[::25]) for k in ['Rth_jc', 'Tj_max']} for n, d in cyc.groupby('DUT')}
FAIL = cyc.groupby('DUT').cycle.max(); rows = []; curv = {}
for ind in ['Rth_jc', 'Tj_max']:
    for te in SER:
        th = np.mean([np.nanmedian(SER[o][ind][1][-8:]) for o in SER if o != te]); x, y = SER[te][ind]; ok = ~np.isnan(y); x, y = x[ok], y[ok]
        for f in [.5, .6, .7, .8]:
            kk = x <= f*FAIL[te]; xx = np.arange(f*FAIL[te], 1.6*FAIL[te], 25.)
            for kind in ['Lineal', 'Cuadrática', 'Exponencial']:
                try: yy = ajuste(kind, x[kk], y[kk], xx); pred_ = xx[np.argmax(yy >= th)] if (yy >= th).any() else np.nan
                except RuntimeError: yy, pred_ = None, np.nan
                curv[(ind, te, f, kind)] = (xx, yy, th); rows.append(dict(indicador=ind, modelo=kind, DUT=te, corte=f, error=pred_ - FAIL[te]))
for te in SER: rows += [dict(indicador='—', modelo='Baseline: vida media', DUT=te, corte=f, error=np.mean([FAIL[o] for o in SER if o != te]) - FAIL[te]) for f in [.5, .6, .7, .8]]
pb = pd.DataFrame(rows); pb['abs'] = pb.error.abs()
print('B · Error absoluto medio del ciclo de fallo predicho [ciclos], por corte (solo DUT con cruce del umbral):')
display(pb.pivot_table(index=['indicador', 'modelo'], columns='corte', values='abs', aggfunc='mean').round(0))
print('DUT (de 3) en los que la extrapolación llega a cruzar el umbral:')
display(pb.pivot_table(index=['indicador', 'modelo'], columns='corte', values='error', aggfunc='count'))"""),
(C, """fig = make_subplots(rows=1, cols=3, subplot_titles=[f'Test: {n}' for n in SER], shared_yaxes=True)
for i, te in enumerate(SER, 1):
    x, y = SER[te]['Tj_max']; fig.add_scatter(x=x, y=y, name='Tj máx (mediana 300 ciclos)', legendgroup='s', showlegend=i == 1, line=dict(color='black'), row=1, col=i)
    for kind, col in [('Lineal', '#1f77b4'), ('Cuadrática', '#d62728'), ('Exponencial', '#2ca02c')]:
        xx, yy, th = curv[('Tj_max', te, .7, kind)]
        if yy is not None: fig.add_scatter(x=xx, y=yy, name=kind, legendgroup=kind, showlegend=i == 1, line=dict(color=col, dash='dash'), row=1, col=i)
    fig.add_hline(y=th, line_dash='dot', line_color='gray', row=1, col=i); fig.add_vline(x=FAIL[te], line_color='black', line_dash='dot', row=1, col=i)
fig.update_xaxes(title_text='Ciclo'); fig.update_yaxes(title_text='Tj máx [°C]', col=1, range=[185, 240])
fig.update_layout(height=430, title='Extrapolación de Tj máx desde el 70 % de la vida (línea punteada vertical = fallo real; horizontal = umbral)'); fig.show()"""),
(M, """**Lectura:** **A.** Dar la historia como secuencia mejora un poco: con solo Tj máx, Ridge llega a error de vida consumida 0.060 (≈ 6 % de la vida), R² = 0.92 y RUL derivada de ≈ 2 260 ciclos, frente a 0.087, 0.82 y 3 250 de la referencia por edad (en el §7: 0.069 y ≈ 2 480). El MLP y el random forest no mejoran a Ridge: la relación es casi lineal y con 2 DUT de entrenamiento una red no tiene datos para aprender más. Rth,j-c y el conjunto *Todos* siguen peor que la edad.

**B.** Extrapolar la serie propia no da un método consistente. La cuadrática sobre Tj máx tiene errores de 1 230–3 630 ciclos (referencia: 3 550), pero el error no baja al acercarse al fallo (para Rth,j-c cuadrática sube de 2 980 a 4 610 entre el corte de 50 % y el de 80 %). La tendencia lineal solo cruza el umbral en 1–2 de los 3 DUT con Rth,j-c, así que su error aparente bajo (43 ciclos a 60 %) se calcula sobre un solo DUT y no es fiable. Con n = 3 estas cifras son anecdóticas."""),
(M, """## 9 · Conclusiones
* Los tres DUT muestran incremento monótono de **Rth,j-c** y de **Tj máx**, consistente con fatiga del die-attach; **DUT2** (bond wire cortado) es el que menos sube en Rth (+18.6 %) y no llega al umbral de +20 %, mientras que su Vce_on sí sube (+7.9 %), coherente con un mecanismo dominado por bond wires y no solo por el die-attach.
* La dispersión en vida (35–50 h) entre dispositivos idénticos indica que un modelo de RUL necesita **incertidumbre** (p. ej. filtros de partículas, GPR) y no solo un ajuste determinista.
* El umbral +20 % de Rth se cruza en DUT1 (ciclo 16 670) y DUT3 (13 522); en DUT2 nunca. La extrapolación exponencial con 50 % de datos erra 1 400–2 200 ciclos y con 75 % baja a 570–710 (tabla §6); en DUT2 no es aplicable porque no hay cruce real.
* **Modelos (leave-one-DUT-out):** la vida consumida se predice con error de ≈ 7 % de la vida y R² 0.91 usando variables térmicas (referencia por edad: 8.5 % y 0.84); la RUL derivada tiene un error de ≈ 2 480 ciclos frente a 3 240 de la referencia. Rth,j-c y Vce_on solos no superan a la edad al generalizar entre dispositivos. Alarma de fin de vida: F1 0.86 (térmicas) vs 0.69 (edad). Con solo 3 DUT (vidas de 35–50 h) la mejora es modesta y no concluyente; harían falta más unidades e incertidumbre en la RUL (GPR / filtro de partículas).
* **Series de tiempo:** usar la historia de Tj máx como ventana (Ridge) da el mejor resultado del notebook (error de vida 0.060, R² 0.92, RUL ≈ 2 260 ciclos vs 3 250 de la edad); MLP y random forest no mejoran a Ridge. La extrapolación de la serie hasta un umbral es inestable con 3 DUT (errores de 1 200 a 5 000 ciclos, sin mejorar al acercarse al fallo)."""),
]
cells.insert(1, ("md", open("glossary.md").read()))
build("01_IGBT_power_cycling.ipynb", cells)
