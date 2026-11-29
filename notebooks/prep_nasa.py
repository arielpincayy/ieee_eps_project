"""Extrae del ZIP de NASA (7.8 GB) solo lo liviano: steadyState, config PWM y 1 transitorio por archivo."""
import zipfile, tempfile, os, re, numpy as np, pandas as pd, scipy.io as sio
Z = "../datasets/13. MOSFET Thermal Overstress Aging/MOSFET_Thermal_Overstress_Aging_v0.zip"
ss, cfg, tr = [], [], []
with zipfile.ZipFile(Z) as z, tempfile.TemporaryDirectory() as td:
    for n in sorted(z.namelist()):
        mt = re.search(r"Test_(\d+)_run_(\d+)\.mat$", n)
        if not mt: continue
        t, r = int(mt[1]), int(mt[2])
        p = z.extract(n, td)
        try:
            m = sio.loadmat(p, squeeze_me=True, struct_as_record=False)["measurement"]
            for i, s in enumerate(np.atleast_1d(m.steadyState)):
                d = s.timeDomain
                ss.append((t, r, i, s.timeEpoch, d.supplyVoltage, d.packageTemperature,
                           d.drainSourceVoltage, d.drainCurrent, d.flangeTemperature))
            c = np.atleast_1d(m.pwmTempControllerState)[0]
            cfg.append((t, r, c.lowTemp, c.highTemp, c.shutdownTemp, c.gateVoltage, c.supplyVoltage, c.switchingFrequency, c.dutyCycle))
            x = np.atleast_1d(m.transient)
            for k in {0, len(x)//2, len(x)-1}:
                d = x[k].timeDomain
                tr.append((t, r, k, d.dt, d.drainSourceVoltage, d.drainCurrent, d.gateSourceVoltage))
        except Exception as e:
            print("skip", n, e)
        os.remove(p); print(n, flush=True)
pd.DataFrame(ss, columns="test run idx epoch Vsup Tpkg Vds Id Tflange".split()).to_parquet("cache/nasa_steady.parquet")
pd.DataFrame(cfg, columns="test run lowT highT shutT Vg Vsup fsw duty".split()).to_parquet("cache/nasa_cfg.parquet")
pd.to_pickle(tr, "cache/nasa_transient.pkl")
print("DONE")
