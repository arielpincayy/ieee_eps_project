## 📖 Guía rápida de conceptos (para quien viene de computación)

**Idea central.** Los transistores de potencia son *interruptores* que manejan corrientes grandes (decenas de amperios). Cada vez que conducen o conmutan **se calientan**; el calor se enciende y apaga miles de veces y, como los materiales se dilatan distinto, el paquete se **fatiga** hasta fallar (como doblar un alambre una y otra vez). Estos datasets miden ese envejecimiento. Predecirlo es el objetivo (*prognostics*).

### Dispositivos
| Término | Qué es |
|---|---|
| **IGBT** / **MOSFET** | Dos tipos de transistor de potencia usados como interruptor controlado por un voltaje en la compuerta (*gate*). El IGBT maneja más tensión; el MOSFET conmuta más rápido. |
| **DUT** | *Device Under Test*: la unidad que se somete a la prueba (DUT1, DUT2, DUT3 = tres muestras). |
| **Die** | El chip de silicio desnudo dentro del módulo. |
| **Bond wire** | Hilos finos que conectan el chip con los terminales externos. Si se desprenden (*lift-off*) la corriente se redistribuye y el dispositivo se degrada. |
| **Die-attach / solder** | Capa de soldadura o pasta que une el chip al sustrato y conduce el calor hacia afuera. Es el punto débil típico. |
| **Delaminación** | Separación de capas (grietas) que empeora la conducción térmica. |
| **Heatsink (disipador)** | Pieza metálica que evacúa el calor al aire o a un líquido. |

### Magnitudes eléctricas (analogía: agua en tuberías)
| Símbolo | Significado | Unidad |
|---|---|---|
| $I_c$, $I_d$ | Corriente por el colector (IGBT) / drenador (MOSFET) — el "caudal" | A (amperios) |
| $V_{ce}$, $V_{ds}$ | Voltaje entre colector–emisor / drenador–fuente: la caída de tensión **sobre** el interruptor — la "presión perdida" | V (voltios) |
| $V_{ce,on}$ | Ese voltaje mientras el interruptor está **encendido**. Si sube a corriente fija, la resistencia interna aumentó → degradación. | V |
| $R=V/I$ | Ley de Ohm: resistencia | Ω (ohmios) |
| $P=V\cdot I$ | Potencia disipada en forma de calor. Aquí $P_{ce}=V_{ce}\,I_c$ (*pérdidas por conducción*). | W (vatios) |
| $R_{ds}$, $R_{ds,on}$ | Resistencia drenador–fuente encendido. En el notebook NASA se aproxima como $V_{ds}/I_d$ (indicador relativo). | Ω |

![Capas de un módulo y circuito térmico equivalente](../report/fig/modulo_capas.png)

*Izq.: capas por las que viaja el calor del chip al disipador y los dos fallos típicos. Der.: cada capa es una resistencia térmica en serie (esquema ilustrativo, no a escala).*

### Magnitudes térmicas (misma ley de Ohm, pero con calor)
| Símbolo | Significado |
|---|---|
| $T_j$ | Temperatura de la **unión** (*junction*): el chip, el punto más caliente. |
| $T_c$ | Temperatura de la **carcasa** (*case*). |
| $T_{amb}$ | Temperatura **ambiente**. |
| $R_{th}$ [K/W] | **Resistencia térmica**: cuántos grados sube la temperatura por cada vatio disipado. $R_{th,j\text{-}c}=(T_j-T_c)/P$. Analogía exacta con $R=V/I$ (temperatura ↔ voltaje, potencia ↔ corriente). **Si sube con el tiempo, el calor sale peor → el paquete se deterioró.** |
| $Z_{th}(t)$ | **Impedancia térmica transitoria**: $R_{th}$ que depende del tiempo, o sea la *respuesta al escalón* del sistema térmico (cuánto sube la temperatura tras $t$ segundos de aplicar potencia). Su valor final es $R_{th}$. |
| K/W vs °C/W | Equivalentes: una diferencia de 1 K es una diferencia de 1 °C. |

### Pruebas y degradación
| Término | Qué es |
|---|---|
| **Power cycling** | Encender/apagar la corriente para calentar y enfriar el dispositivo repetidamente hasta que falle (aquí 6 s ON / 2 s OFF). |
| **Thermal cycling** | Lo mismo pero cambiando la temperatura del ambiente (p. ej. −55 °C ↔ +150 °C) en una cámara. |
| **Fatiga térmica** | Cada material se dilata distinto (*CTE mismatch*); los ciclos acumulan grietas. |
| **AQG 324** | Guía europea de calificación de módulos de potencia; define como fin de vida típico **+20 % de $R_{th}$** (el criterio usado en el notebook 1). |
| **BLT** | *Bond-Line Thickness*: espesor de la capa de unión. Más gruesa ⇒ más $R_{th}$. |
| **Ag sinterizada, SAC, epoxy** | Tres materiales de unión: plata sinterizada (muy buen conductor), soldadura SAC (estaño-plata-cobre, estándar) y epoxy (adhesivo, peor conductor). |
| **Microfluídico** | Enfriamiento con microcanales por los que pasa agua; caudal en µl/s. |

### Conceptos de datos / prognostics
| Término | Qué es |
|---|---|
| **Health indicator (HI)** | Variable que crece (o decrece) de forma monótona con el desgaste, como $R_{th}$ o $V_{ce,on}$. Es el "feature" para predecir. |
| **SoH** | *State of Health*: qué tan degradado está el dispositivo (0–100 %). |
| **RUL** | *Remaining Useful Life*: tiempo/ciclos que le quedan antes de alcanzar el criterio de fallo. |
| **Arrhenius, $E_a$** | Modelo de que muchos procesos de desgaste se aceleran exponencialmente con la temperatura: tasa $\propto e^{-E_a/(k_B T)}$, con $E_a$ la *energía de activación* (eV) y $k_B$ la constante de Boltzmann. |
| **Spearman ρ** | Correlación de rangos: mide si dos variables crecen juntas aunque no de forma lineal (±1 = monótona perfecta). |
| **Test de Welch** | Prueba *t* para comparar medias de dos grupos sin suponer varianzas iguales; el *p-valor* bajo indica que la diferencia no parece azar. |
| **Media móvil** | Promedio sobre una ventana deslizante; se usa aquí para filtrar el ruido de conmutación. |
| **MAE / RMSE** | Error absoluto medio / raíz del error cuadrático medio de una predicción, en las unidades de la variable (ciclos, %, Ω…). Menor es mejor; RMSE penaliza más los errores grandes. |
| **R²** | Fracción de la variación explicada por el modelo frente a predecir siempre la media (1 = perfecto, 0 = igual que la media, < 0 = peor que la media). |
| **AUC / F1 / Bal_acc** | Métricas de clasificación: AUC (0.5 = azar, 1 = perfecto) mide si el modelo ordena bien los casos; F1 combina precisión y exhaustividad; *Bal_acc* promedia el acierto de cada clase. |
| **Leave-one-out / GroupKFold** | Validación que deja fuera una unidad (un DUT, un test, una muestra) mientras el modelo se entrena con el resto; mide si el modelo generaliza a unidades nuevas. |
| **Persistencia** | Predicción trivial "el futuro = el último valor observado"; es la referencia mínima que un modelo de pronóstico debe superar. |
