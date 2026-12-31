"""Run GREB on the REAL Google 2019 CC-BY trace and regenerate all outputs."""
import json, time, numpy as np, pandas as pd
from dataclasses import asdict
from greb_sim import Config, run_policy, latency_cdf

RAW = ("https://raw.githubusercontent.com/alejandrofdez-us/"
       "datacenter-traces-datasets/main/google2019/"
       "instance_usage_grouped_300_seconds_month.csv")
LOCAL = ("/home/claude/alejandrofdez-us/datacenter-traces-datasets/"
         "google2019/instance_usage_grouped_300_seconds_month.csv")

# 28 days of real data at 5-min cadence -> 8064 windows
cfg = Config(days=28, minutes_per_window=5)
assert cfg.n_windows == 8064, cfg.n_windows

t0 = time.time()
try:
    avg_cpu = pd.read_csv(RAW, usecols=["avg_cpu"])["avg_cpu"].astype("float32").to_numpy()
    src = "GitHub raw (pulled)"
except Exception:
    avg_cpu = pd.read_csv(LOCAL, usecols=["avg_cpu"])["avg_cpu"].astype("float32").to_numpy()
    src = "local clone"
avg_cpu = avg_cpu[:cfg.n_windows]

# Real utilization -> proportional demand curve; absolute scale set by lam_base
demand = avg_cpu / avg_cpu.mean()
lam = (cfg.lam_base * demand).astype(np.float32)
N = (lam.astype(np.float64) * (cfg.minutes_per_window * 60.0))

# Time-of-day for synthetic carbon-intensity (CI series is synthetic; the
# WORKLOAD is real). 288 five-min windows per day.
W = cfg.n_windows
t = np.arange(W)
mpd = 24 * 60 // cfg.minutes_per_window
tod = (t % mpd) / mpd
day = (t // mpd)
rng = np.random.default_rng(cfg.seed)
ci = (cfg.ci_mean + cfg.ci_amp * np.sin(2*np.pi*(tod - 0.62))
      + rng.normal(0, 8.0, size=W)).astype(np.float32)
ci = np.clip(ci, 80.0, None)

base_a, base_s = run_policy(lam, N, ci, cfg, "baseline")
green_a, green_s = run_policy(lam, N, ci, cfg, "green", 1.0)
gca_a, gca_s = run_policy(lam, N, ci, cfg, "green_carbon", 1.0)

def deltas(p, b):
    return dict(energy_saved_kwh=b["energy_kwh"]-p["energy_kwh"],
        energy_saved_pct=100*(1-p["energy_kwh"]/b["energy_kwh"]),
        co2_saved_kg=b["co2_kg"]-p["co2_kg"],
        co2_saved_pct=100*(1-p["co2_kg"]/b["co2_kg"]),
        replica_hours_saved_pct=100*(1-p["replica_hours"]/b["replica_hours"]))
green_d, gca_d = deltas(green_a, base_a), deltas(gca_a, base_a)

sweep = []
for a in np.linspace(0, 1, 11):
    ag, _ = run_policy(lam, N, ci, cfg, "green", float(a))
    sweep.append(dict(a=float(a), budget_consumed_frac=ag["budget_consumed_frac"],
        energy_saved_pct=100*(1-ag["energy_kwh"]/base_a["energy_kwh"]),
        co2_saved_pct=100*(1-ag["co2_kg"]/base_a["co2_kg"]),
        viol_rate=ag["viol_rate"]))

runtime = time.time() - t0
out = dict(config=asdict(cfg),
    data_source=dict(trace="Google ClusterData2019 instance usage (300s, 1 month)",
        repo="alejandrofdez-us/datacenter-traces-datasets", file="google2019/instance_usage_grouped_300_seconds_month.csv",
        license="CC-BY-4.0", column="avg_cpu", fetched_from=src, n_rows=int(W)),
    derived=dict(EB=cfg.EB, kappa=cfg.kappa, U_star=cfg.U_star, n_windows=W),
    baseline=base_a, green=green_a, green_carbon=gca_a,
    green_delta=green_d, green_carbon_delta=gca_d, sweep=sweep, runtime_s=runtime)
json.dump(out, open("out/results_real.json","w"), indent=2)

series = pd.DataFrame(dict(window=t, tod=tod, day=day, N=N, ci=ci,
    base_n=base_s["n"], base_util=base_s["util"], base_pv=base_s["pv"],
    base_kwh=base_s["energy_kwh"], base_co2=base_s["co2_kg"],
    green_n=green_s["n"], green_util=green_s["util"], green_pv=green_s["pv"],
    green_kwh=green_s["energy_kwh"], green_co2=green_s["co2_kg"],
    gca_n=gca_s["n"], gca_util=gca_s["util"], gca_pv=gca_s["pv"],
    gca_kwh=gca_s["energy_kwh"], gca_co2=gca_s["co2_kg"]))
series.to_parquet("out/series_real.parquet", index=False)

def rowfmt(name, a, dl=None):
    return (f"{name:12s} {a['energy_kwh']:9.1f} {a['co2_kg']:9.1f} "
            f"{a['slo_adherence']*100:10.4f} {a['budget_consumed_frac']*100:7.1f} "
            f"{a['mean_util']:7.3f} "
            f"{(dl['energy_saved_pct'] if dl else 0):7.1f} "
            f"{(dl['co2_saved_pct'] if dl else 0):7.1f}")
print(f"SOURCE: {src}  |  trace rows={W}  |  requests={N.sum():.3e}  |  runtime={runtime:.2f}s")
print(f"{'Policy':12s} {'kWh':>9s} {'kgCO2e':>9s} {'SLO%':>10s} {'Bud%':>7s} {'util':>7s} {'dE%':>7s} {'dCO2%':>7s}")
print(rowfmt("Baseline", base_a))
print(rowfmt("GREB-Energy", green_a, green_d))
print(rowfmt("GREB-Carbon", gca_a, gca_d))
print(f"replica-hours saved (GREB-Energy): {green_d['replica_hours_saved_pct']:.1f}%")
print(f"carbon per unit budget  green={green_d['co2_saved_kg']/green_a['budget_consumed_frac']:.0f}  "
      f"gca={gca_d['co2_saved_kg']/gca_a['budget_consumed_frac']:.0f} kg/EB-frac")
