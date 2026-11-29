from nbtool import build
import sys, os
M, C = "md", "code"
concl = open("nb3_concl.md").read() if os.path.exists("nb3_concl.md") else "## Conclusiones\n(pendiente)"
cells = [
(M, """# 03 · NASA PCoE — MOSFET Thermal Overstress Aging

**Dataset:** MOSFETs de potencia (IRF520N, encapsulado TO-220) sometidos a *estrés térmico* con un controlador PWM que conmuta el dispositivo para calentarlo hasta una temperatura objetivo y mantenerlo. 42 tests, 106 archivos `.mat` (7.8 GB comprimido) con tres tipos de registro:

| Registro | Contenido |
|---|---|
| `steadyState` | Vsup, Vds, Id, temperatura de encapsulado y de brida, ~1.9 M muestras en total |
| `transient` | Formas de onda de 5000 puntos (dt = 0.2 µs): Vgs, Vds, Id |
| `pwmTempControllerState` | Parámetros del controlador (temperaturas objetivo, frecuencia, duty) |

**Flujo de trabajo:** el script `prep_nasa.py` extrae del ZIP solo lo liviano (steady-state + configuración + 3 transitorios por archivo) a `cache/`. Este notebook trabaja sobre esa caché.

**Pregunta central:** ¿cómo evoluciona la resistencia aparente `Rds = Vds/Id` (proxy de Rds,on) con el tiempo bajo estrés, y depende de la temperatura de operación?

> ⚠️ Caveat: `Vds/Id` no es exactamente la Rds,on del datasheet (Vds ≈ 5 V con Id ≈ 2–3 A implica ~2 Ω, muy por encima de la Rds,on nominal), por lo que se usa solo como **indicador relativo** de degradación."""),
(C, """import numpy as np, pandas as pd
import plotly.express as px, plotly.graph_objects as go
from plotly.subplots import make_subplots
from scipy import stats
pd.options.display.float_format = '{:,.3f}'.format
px.defaults.template = 'plotly_white'
ss = pd.read_parquet('cache/nasa_steady.parquet'); cfg = pd.read_parquet('cache/nasa_cfg.parquet')
tr = pd.read_pickle('cache/nasa_transient.pkl')
ss['Rds'] = ss.Vds / ss.Id
ss['h'] = (ss.epoch - ss.groupby('test').epoch.transform('min')) * 24     # epoch en días (datenum)
print(f'{len(ss):,} muestras steady-state · {ss.test.nunique()} tests · {ss.groupby(["test","run"]).ngroups} archivos')
ss.head()"""),
(M, """## 1 · Visión general de los tests
`shutT` es la temperatura de apagado de seguridad del controlador y define el nivel de estrés. Los tests 1, 40 y 42 usan consignas atípicas (`lowT/highT` ≈ 99, 249, 259 u otro duty cycle) y se marcan aparte."""),
(C, """c = cfg.groupby('test').agg(archivos=('run', 'nunique'), shutT=('shutT', 'max'), duty=('duty', 'first'))
t = ss.groupby('test').agg(muestras=('idx', 'size'), horas=('h', 'max'), Tpkg_max=('Tpkg', 'max'))
over = c.join(t); over['atípico'] = over.index.isin([1, 40, 42]) | (over.duty != 40)
fig = px.bar(over.reset_index(), x='test', y='horas', color='shutT', hover_data=['archivos', 'muestras', 'Tpkg_max', 'duty'],
             color_continuous_scale='Turbo', title='Duración registrada por test (color = temperatura de apagado)')
fig.update_layout(height=420, yaxis_title='Horas'); fig.show()
over.T"""),
(M, """## 2 · Calidad de datos: estados ON/OFF
La distribución de corriente es bimodal: el MOSFET alterna entre conducción (Id ≈ 2–3 A) y corte (Id ≈ 0.08 A). Solo las muestras en ON dan una Rds interpretable."""),
(C, """smp = ss.sample(200_000, random_state=0)
fig = px.histogram(smp[smp.Id < 6], x='Id', nbins=150, log_y=True, title='Distribución de la corriente de drenador (muestra de 200 k)')
fig.update_layout(height=380, xaxis_title='Id [A]'); fig.show()
on = ss[(ss.Id > 1) & (ss.Vds > 0) & (ss.Rds < 6)].copy()
print(f'Muestras ON válidas: {len(on):,} ({len(on)/len(ss):.1%})')"""),
(M, """## 3 · Caso de estudio: Test 9
Serie temporal completa con *range slider*. Las líneas verticales marcan el cambio de archivo (`run`)."""),
(C, """def case(test):
    d = on[on.test == test]; d = d.iloc[::max(len(d)//8000, 1)]
    fig = make_subplots(rows=4, cols=1, shared_xaxes=True, vertical_spacing=.03,
                        subplot_titles=('Tpkg [°C]', 'Id [A]', 'Vds [V]', 'Rds = Vds/Id [Ω]'))
    for r, y in enumerate(['Tpkg', 'Id', 'Vds', 'Rds'], 1):
        fig.add_scatter(x=d.h, y=d[y], mode='markers', marker=dict(size=3), showlegend=False, row=r, col=1)
    for h in on[on.test == test].groupby('run').h.min().iloc[1:]:
        fig.add_vline(x=h, line_dash='dot', line_color='gray')
    fig.update_layout(height=820, title=f'Test {test}', xaxis4_rangeslider_visible=True, xaxis4_title='Horas')
    fig.show()
case(9)"""),
(M, """**Lectura:** tras el calentamiento inicial la temperatura queda regulada (~133 °C), pero Id cae y Vds sube lentamente: **Rds aparente crece a temperatura constante**, es decir, degradación real y no efecto térmico."""),
(M, """## 4 · Rds normalizada en todos los tests
Para aislar la degradación de la dependencia con la temperatura, se usan solo las muestras con Tpkg dentro de ±3 °C de la mediana del test (régimen estacionario), y se normaliza por el valor inicial (mediana del primer 5 % de esas muestras). Se promedia por bloques de tiempo para aligerar el gráfico."""),
(C, """rows, curves = [], []
for tst, d in on.groupby('test'):
    Tm = d.Tpkg.median(); d = d[(d.Tpkg - Tm).abs() < 3].sort_values('h')
    if len(d) < 400: continue
    k = max(len(d)//20, 50)
    r0, r1 = d.Rds.iloc[:k].median(), d.Rds.iloc[-k:].median(); H = d.h.iloc[-1] - d.h.iloc[0]
    rows.append(dict(test=tst, shutT=cfg[cfg.test == tst].shutT.max(), Tpkg_med=Tm, horas=H, muestras=len(d), Rds0=r0, Rds_fin=r1, cambio_pct=100*(r1/r0-1), tasa_pct_h=100*(r1/r0-1)/H if H > 0 else np.nan))
    b = d.assign(bin=pd.qcut(d.h, min(60, len(d)//50), duplicates='drop')).groupby('bin', observed=True).agg(h=('h', 'mean'), Rds=('Rds', 'median'))
    curves.append(b.assign(test=tst, Rds_n=b.Rds / r0, Tpkg_med=Tm))
sm = pd.DataFrame(rows).set_index('test'); cv = pd.concat(curves)
fig = px.line(cv.reset_index(drop=True), x='h', y='Rds_n', line_group='test', color=cv.test.astype(str).values, hover_data=['Tpkg_med'])
fig.update_layout(height=520, title='Rds/Rds0 a temperatura estacionaria (cada línea = un test)', xaxis_title='Horas', yaxis_title='Rds / Rds0')
fig.update_xaxes(type='log'); fig.show()
sm.round(3)"""),
(M, """## 5 · ¿Depende la degradación de la temperatura?
Relación entre la temperatura de operación (mediana de Tpkg) y el cambio total / la tasa de aumento de Rds. Los tests muy cortos (< 0.1 h) se excluyen de la tasa por ser ruidosos."""),
(C, """q = sm[(sm.horas >= 0.1) & (sm.index.isin([1, 40, 42]) == False)].copy()
fig = make_subplots(rows=1, cols=2, subplot_titles=('Cambio total de Rds [%]', 'Tasa de cambio [% / h]'))
for i, y in enumerate(['cambio_pct', 'tasa_pct_h'], 1):
    fig.add_scatter(x=q.Tpkg_med, y=q[y], mode='markers+text', text=q.index, textposition='top center', marker=dict(size=q.horas.clip(upper=60)/3+6, color=q.horas, colorscale='Viridis', showscale=i == 2, colorbar=dict(title='horas')), showlegend=False, row=1, col=i)
fig.update_xaxes(title_text='Tpkg mediana [°C]'); fig.update_layout(height=450); fig.show()
for y in ['cambio_pct', 'tasa_pct_h']:
    rs = stats.spearmanr(q.Tpkg_med, q[y]); print(f'Spearman Tpkg vs {y}: rho = {rs.statistic:.2f}, p = {rs.pvalue:.3g} (n = {len(q)})')"""),
(M, """## 6 · Modelo tipo Arrhenius de la tasa de degradación
Si el mecanismo es térmicamente activado, `ln(tasa) ∝ −Ea/(k·T)`. Se ajusta con los tests de tasa positiva; con tan pocos puntos y temperaturas de encapsulado (no de unión) el resultado es solo orientativo."""),
(C, """kB = 8.617e-5
a = q[q.tasa_pct_h > 0].copy(); a['invkT'] = 1 / (kB * (a.Tpkg_med + 273.15)); a['ln_rate'] = np.log(a.tasa_pct_h)
r = stats.linregress(a.invkT, a.ln_rate)
fig = px.scatter(a, x='invkT', y='ln_rate', hover_name=a.index, title=f'Arrhenius aparente: Ea ≈ {-r.slope:.2f} eV (R² = {r.rvalue**2:.2f}, p = {r.pvalue:.2g}, n = {len(a)})')
xx = np.linspace(a.invkT.min(), a.invkT.max(), 20); fig.add_scatter(x=xx, y=r.intercept + r.slope*xx, mode='lines', name='ajuste')
fig.update_layout(height=430, xaxis_title='1/(kB·T) [1/eV]', yaxis_title='ln(tasa [%/h])'); fig.show()"""),
(M, """## 7 · Formas de onda transitorias: inicio vs. final
Comparación del primer y último transitorio guardado de un test largo (Vgs, Vds, Id; 1 ms por registro)."""),
(C, """TT = 34
w = [x for x in tr if x[0] == TT]; first, last = min(w, key=lambda x: (x[1], x[2])), max(w, key=lambda x: (x[1], x[2]))
fig = make_subplots(rows=1, cols=3, subplot_titles=('Vgs [V]', 'Vds [V]', 'Id [A]'), shared_xaxes=True)
for lab, x in [('primero', first), ('último', last)]:
    t = np.arange(len(x[4])) * x[3] * 1e6
    for i, y in enumerate([x[6], x[4], x[5]], 1):
        fig.add_scatter(x=t, y=y, name=lab, legendgroup=lab, showlegend=i == 1, row=1, col=i)
fig.update_xaxes(title_text='t [µs]'); fig.update_layout(height=420, title=f'Test {TT}'); fig.show()"""),
(M, """## 8 · Modelos de degradación (validación por test)
Se arma una tabla de ventanas: para cada test (excepto 1, 40, 42 y los de < 0.1 h) se toma el régimen estacionario (|Tpkg − mediana| < 3 °C), se divide en hasta 60 bloques de igual número de muestras y se guarda la mediana de `Tpkg`, `Id`, `Vds` y la `Rds/Rds0` de cada bloque. Para medir generalización a **tests nunca vistos**, la validación es *GroupKFold* (5 folds) agrupando por test, así ningún test aparece a la vez en entrenamiento y validación.

* **Regresión:** predecir `Rds/Rds0` (cuánto ha degradado).
* **Detección:** "degradado" = `Rds/Rds0 ≥ 1.10`.
* **Pronóstico:** con la historia (`Rds/Rds0` actual y su cambio en 5 bloques) predecir el valor 10 bloques después; referencia = persistencia (repetir el valor actual).

Conjuntos de variables: *condiciones* (horas, temperatura, apagado `shutT`), *eléctricas* (`Id`, `Vds`, `Tpkg` absolutos, sin normalizar) y ambas."""),
(C, """from sklearn.linear_model import Ridge
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import GroupKFold
from sklearn.metrics import mean_absolute_error, r2_score, roc_auc_score, f1_score, balanced_accuracy_score
shut = cfg.groupby('test').shutT.max(); parts = []
for tst, d in on.groupby('test'):
    if tst in (1, 40, 42): continue
    Tm = d.Tpkg.median(); d = d[(d.Tpkg - Tm).abs() < 3].sort_values('h')
    if len(d) < 400 or d.h.iloc[-1] - d.h.iloc[0] < .1: continue
    r0 = d.Rds.iloc[:max(len(d)//20, 50)].median()
    b = d.assign(bin=pd.qcut(np.arange(len(d)), min(60, len(d)//50), labels=False)).groupby('bin').agg(h=('h', 'mean'), Tpkg=('Tpkg', 'median'), Id=('Id', 'median'), Vds=('Vds', 'median'), Rds=('Rds', 'median'))
    parts.append(b.assign(test=tst, shutT=shut[tst], Rds_n=b.Rds / r0, k=np.arange(len(b))))
MD = pd.concat(parts, ignore_index=True); MD['degradado'] = (MD.Rds_n >= 1.10).astype(int)
gkf = GroupKFold(5); grp = MD.test.values
print(f'{len(MD)} ventanas · {MD.test.nunique()} tests · degradadas (≥ +10 %): {MD.degradado.mean():.1%}')
FS3 = {'Condiciones (h, Tpkg, shutT)': ['h', 'Tpkg', 'shutT'], 'Eléctricas (Id, Vds, Tpkg)': ['Id', 'Vds', 'Tpkg'], 'Condiciones + eléctricas': ['h', 'Tpkg', 'shutT', 'Id', 'Vds']}
R3 = {'Ridge': lambda: make_pipeline(StandardScaler(), Ridge(1.0)), 'RandomForest': lambda: RandomForestRegressor(200, min_samples_leaf=10, random_state=0, n_jobs=-1)}
rows = [dict(variables='Baseline: media global', modelo='—', MAE=mean_absolute_error(MD.Rds_n, np.full(len(MD), MD.Rds_n.mean())), R2=0.0, AUC=np.nan, F1=np.nan, Bal_acc=np.nan)]
for fs, cols in FS3.items():
    pc = np.zeros(len(MD))
    for a, b in gkf.split(MD, groups=grp):
        pc[b] = RandomForestClassifier(200, min_samples_leaf=10, class_weight='balanced', random_state=0, n_jobs=-1).fit(MD.loc[a, cols], MD.degradado[a]).predict_proba(MD.loc[b, cols])[:, 1]
    for mn, mk in R3.items():
        p = np.zeros(len(MD))
        for a, b in gkf.split(MD, groups=grp): p[b] = mk().fit(MD.loc[a, cols], MD.Rds_n[a]).predict(MD.loc[b, cols])
        rows.append(dict(variables=fs, modelo=mn, MAE=mean_absolute_error(MD.Rds_n, p), R2=r2_score(MD.Rds_n, p),
                         AUC=roc_auc_score(MD.degradado, pc), F1=f1_score(MD.degradado, pc > .5), Bal_acc=balanced_accuracy_score(MD.degradado, pc > .5)))
print('Regresión de Rds/Rds0 (MAE, R²) y detección de "degradado" con random forest (AUC, F1, Bal_acc; mismas variables), GroupKFold por test:')
pd.DataFrame(rows).set_index(['variables', 'modelo']).round(3)"""),
(C, """H = 10
MD = MD.sort_values(['test', 'k']).reset_index(drop=True)
MD['cambio5'] = MD.groupby('test').Rds_n.diff(5); MD['objetivo'] = MD.groupby('test').Rds_n.shift(-H)
FD = MD.dropna(subset=['cambio5', 'objetivo']).reset_index(drop=True); gf = FD.test.values
FF = {'Solo historia (Rds_n, cambio5)': ['Rds_n', 'cambio5'], 'Historia + condiciones': ['Rds_n', 'cambio5', 'h', 'Tpkg', 'shutT']}
rows = [dict(variables='Persistencia (repetir valor actual)', modelo='—', MAE=mean_absolute_error(FD.objetivo, FD.Rds_n), R2=r2_score(FD.objetivo, FD.Rds_n))]
for fs, cols in FF.items():
    for mn, mk in R3.items():
        p = np.zeros(len(FD))
        for a, b in gkf.split(FD, groups=gf): p[b] = mk().fit(FD.loc[a, cols], FD.objetivo[a] - FD.Rds_n[a]).predict(FD.loc[b, cols]) + FD.Rds_n[b]
        rows.append(dict(variables=fs, modelo=mn, MAE=mean_absolute_error(FD.objetivo, p), R2=r2_score(FD.objetivo, p)))
print(f'Pronóstico de Rds/Rds0 a {H} bloques ({len(FD)} ventanas, {FD.test.nunique()} tests):')
pd.DataFrame(rows).set_index(['variables', 'modelo']).round(4)"""),
(M, """**Lectura:** **Detección.** Con solo condiciones (horas, temperatura, `shutT`) el random forest alcanza AUC 0.81 y F1 0.55; con `Id`, `Vds` y `Tpkg` absolutos sube a AUC 0.91 y F1 0.73, y con ambos a AUC 0.97, F1 0.86 y precisión balanceada 0.91. **Regresión:** el mejor (random forest, ambos conjuntos) tiene MAE 0.057 y R² 0.30 frente a MAE 0.104 de predecir la media; Ridge casi no mejora (R² 0.03–0.19), lo que indica una relación no lineal. **Pronóstico a 10 bloques:** ningún modelo supera a la persistencia (MAE 0.064–0.072 vs 0.056); el ruido de Rds y las diferencias entre tests dominan, y el cambio reciente no aporta información. **Cuidado:** `Id` y `Vds` son justamente los factores de Rds, así que detectar con ellas no es independiente de la etiqueta, y `h` está confundida con el diseño experimental (los tests largos son de menor temperatura)."""),
(M, concl),
]
cells.insert(1, ("md", open("glossary.md").read()))
build("03_NASA_MOSFET_thermal_overstress.ipynb", cells)
