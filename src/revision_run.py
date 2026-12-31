"""Revision analysis addressing peer-review comments.
Real NESO carbon-intensity + real Google/Azure workloads; static-baseline sweep;
heavy-tail (M/G/1) sensitivity; burst-injection reversion check."""
import os, json, time, urllib.request, numpy as np, pandas as pd
from dataclasses import asdict, replace
from greb_sim import Config, run_policy, latency_cdf

os.makedirs("out", exist_ok=True)
CACHE = os.environ.get("GREB_DATA", "data_cache"); os.makedirs(CACHE, exist_ok=True)
URLS = {
    "google": "https://raw.githubusercontent.com/alejandrofdez-us/datacenter-traces-datasets/main/google2019/instance_usage_grouped_300_seconds_month.csv",
    "azure":  "https://raw.githubusercontent.com/alejandrofdez-us/datacenter-traces-datasets/main/azure_v2/vm_cpu_readings_month_aggregated_cpu_mem_no_timestamp.csv",
    "neso":   "https://raw.githubusercontent.com/OSUKED/CIDataPortal/master/data/national_emissions.csv",
}
def fetch(key):
    """Download a CC-BY source CSV once, cache locally, return the path."""
    p = os.path.join(CACHE, key + ".csv")
    if not os.path.exists(p):
        print(f"[fetch] {key} <- {URLS[key]}")
        urllib.request.urlretrieve(URLS[key], p)
    return p

WIN = 8064  # 28 days @ 5-min

# ---------------------------------------------------------------- real carbon
def load_carbon(n=WIN):
    df = pd.read_csv(fetch("neso"), usecols=["datetime", "actual"])
    df["datetime"] = pd.to_datetime(df["datetime"], utc=True)
    df = df.dropna(subset=["actual"]).set_index("datetime").sort_index()
    seg = df.loc["2019-05-01":"2019-06-10", "actual"].astype("float32")
    # half-hourly -> 5-min via linear interpolation
    s5 = seg.resample("5min").interpolate("linear")
    vals = s5.to_numpy()[:n]
    assert len(vals) == n, f"carbon series too short: {len(vals)}"
    return vals, f"NESO national actual CI, 2019-05-01..+28d, {seg.index[0].date()}"

def load_workload(path, col, n=WIN):
    s = pd.read_csv(path, usecols=[col])[col].astype("float32").to_numpy()
    s = s[:n]
    demand = s / s.mean()
    return demand

ci, ci_src = load_carbon()
print(f"[carbon] real NESO: min={ci.min():.0f} mean={ci.mean():.0f} max={ci.max():.0f} gCO2/kWh")

cfg = Config(days=28, minutes_per_window=5)
EB = cfg.EB

def build(lam_demand, cfg):
    lam = (cfg.lam_base * lam_demand).astype(np.float32)
    N = lam.astype(np.float64) * (cfg.minutes_per_window * 60.0)
    return lam, N

def deltas(p, b):
    return dict(energy_saved_pct=100*(1-p["energy_kwh"]/b["energy_kwh"]),
                co2_saved_pct=100*(1-p["co2_kg"]/b["co2_kg"]),
                co2_saved_kg=b["co2_kg"]-p["co2_kg"],
                energy_saved_kwh=b["energy_kwh"]-p["energy_kwh"],
                replica_hours_saved_pct=100*(1-p["replica_hours"]/b["replica_hours"]))

t0 = time.time()

# ============================================================ 1. MAIN: Google + real carbon
g_demand = load_workload(fetch("google"), "avg_cpu")
lam, N = build(g_demand, cfg)
base_a, base_s = run_policy(lam, N, ci, cfg, "baseline")
green_a, green_s = run_policy(lam, N, ci, cfg, "green", 1.0)
gca_a, gca_s = run_policy(lam, N, ci, cfg, "green_carbon", 1.0)
green_d, gca_d = deltas(green_a, base_a), deltas(gca_a, base_a)
sweep = []
for a in np.linspace(0, 1, 11):
    ag, _ = run_policy(lam, N, ci, cfg, "green", float(a))
    sweep.append(dict(a=float(a), budget_consumed_frac=ag["budget_consumed_frac"],
        energy_saved_pct=100*(1-ag["energy_kwh"]/base_a["energy_kwh"]),
        co2_saved_pct=100*(1-ag["co2_kg"]/base_a["co2_kg"])))

# ============================================================ 2. MULTI-TRACE: Azure + real carbon
a_demand = load_workload(fetch("azure"), "cpu_usage")
lam_a, N_a = build(a_demand, cfg)
az_base, _ = run_policy(lam_a, N_a, ci, cfg, "baseline")
az_green, _ = run_policy(lam_a, N_a, ci, cfg, "green", 1.0)
az_gca, _ = run_policy(lam_a, N_a, ci, cfg, "green_carbon", 1.0)
az_gd, az_cd = deltas(az_green, az_base), deltas(az_gca, az_base)

# ============================================================ 3. STATIC-BASELINE SWEEP (Google)
static = []
for ub in [0.50, 0.55, 0.60, 0.65]:
    c2 = replace(cfg, U_base=ub)
    b2, _ = run_policy(lam, N, ci, c2, "baseline")
    g2, _ = run_policy(lam, N, ci, c2, "green", 1.0)
    static.append(dict(U_base=ub,
        base_energy_kwh=b2["energy_kwh"],
        base_budget_pct=b2["budget_consumed_frac"]*100,
        greb_energy_saved_pct=100*(1-g2["energy_kwh"]/b2["energy_kwh"]),
        greb_budget_pct=g2["budget_consumed_frac"]*100,
        greb_vs_U055base_energy_pct=100*(1-g2["energy_kwh"]/base_a["energy_kwh"])))

# ============================================================ 4. HEAVY-TAIL (M/G/1) SENSITIVITY
tail = []
for cv in [1.0, 1.25, 1.5]:
    s = (1.0 + cv**2)/2.0
    k_eff = cfg.kappa * 2.0 / (1.0 + cv**2)
    u_star_eff = float(1.0 + np.log(cfg.budget_safety*EB)/k_eff)
    # mismatch: controller assumes M/M/1 (u_star=cfg.U_star) but true tail is heavier
    mm, _ = run_policy(lam, N, ci, cfg, "green", 1.0, kappa=k_eff, u_star=cfg.U_star)
    base_cv, _ = run_policy(lam, N, ci, cfg, "baseline", kappa=k_eff)
    # matched: controller uses corrected guardrail from measured tail
    matched, _ = run_policy(lam, N, ci, cfg, "green", 1.0, kappa=k_eff,
                            u_star=max(u_star_eff, cfg.U_base))
    tail.append(dict(cv=cv, kappa_eff=k_eff, u_star_corrected=u_star_eff,
        baseline_budget_pct=base_cv["budget_consumed_frac"]*100,
        mismatch_budget_pct=mm["budget_consumed_frac"]*100,
        mismatch_adherence_pct=mm["slo_adherence"]*100,
        matched_budget_pct=matched["budget_consumed_frac"]*100,
        matched_energy_saved_pct=100*(1-matched["energy_kwh"]/base_a["energy_kwh"])))

# ============================================================ 5. BURST-INJECTION reversion (Q1)
lam_b = lam.copy()
burst_lo, burst_hi = 288, 300          # 1 hour of 3x spike on day 1
lam_b[burst_lo:burst_hi] = lam_b[burst_lo:burst_hi] * 3.0
Nb = lam_b.astype(np.float64)*(cfg.minutes_per_window*60.0)
gb_a, gb_s = run_policy(lam_b, Nb, ci, cfg, "green", 1.0)
# cumulative budget consumed over time, and utilization trajectory post-burst
cum = np.cumsum(gb_s["pv"]*Nb)/np.cumsum(Nb)/EB
util_b = gb_s["util"]
post = util_b[burst_hi:burst_hi+24]
# monotone reversion: after burst, utilization target trends back down w/o sign-flip oscillation
dsign = np.sign(np.diff(post))
flips = int(np.sum(dsign[:-1]*dsign[1:] < 0))
burst = dict(peak_budget_pct=float(cum.max()*100),
             final_budget_pct=float(cum[-1]*100),
             util_during_burst=float(util_b[burst_lo:burst_hi].mean()),
             util_recovered=float(util_b[burst_hi+24:burst_hi+120].mean()),
             direction_flips_post_burst=flips)

runtime = time.time()-t0
out = dict(config=asdict(cfg), carbon_source=ci_src, win=WIN,
    derived=dict(EB=EB, kappa=cfg.kappa, U_star=cfg.U_star),
    baseline=base_a, green=green_a, green_carbon=gca_a,
    green_delta=green_d, green_carbon_delta=gca_d, sweep=sweep,
    azure=dict(baseline=az_base, green=az_green, green_carbon=az_gca,
               green_delta=az_gd, green_carbon_delta=az_cd),
    static_baseline=static, tail=tail, burst=burst, runtime_s=runtime)
json.dump(out, open("out/results_rev.json","w"), indent=2)

series = pd.DataFrame(dict(window=np.arange(WIN), N=N, ci=ci,
    base_pv=base_s["pv"], base_util=base_s["util"], base_kwh=base_s["energy_kwh"], base_co2=base_s["co2_kg"],
    green_pv=green_s["pv"], green_util=green_s["util"], green_kwh=green_s["energy_kwh"], green_co2=green_s["co2_kg"],
    gca_pv=gca_s["pv"], gca_util=gca_s["util"], gca_kwh=gca_s["energy_kwh"], gca_co2=gca_s["co2_kg"]))
series.to_parquet("out/series_rev.parquet", index=False)

# ---- report ----
def row(nm,a,d=None): return f"{nm:12s} {a['energy_kwh']:9.1f} {a['co2_kg']:9.1f} {a['slo_adherence']*100:10.4f} {a['budget_consumed_frac']*100:6.1f} {(d['energy_saved_pct'] if d else 0):6.1f} {(d['co2_saved_pct'] if d else 0):6.1f}"
print(f"\n=== MAIN (Google workload + REAL NESO carbon) | {ci_src} ===")
print(f"{'Policy':12s} {'kWh':>9s} {'kgCO2e':>9s} {'SLO%':>10s} {'Bud%':>6s} {'dE%':>6s} {'dCO2%':>6s}")
print(row("Baseline",base_a)); print(row("GREB-Energy",green_a,green_d)); print(row("GREB-Carbon",gca_a,gca_d))
print(f"carbon/budget: green={gca_d['co2_saved_kg']/gca_a['budget_consumed_frac']:.0f} vs ... green-E={green_d['co2_saved_kg']/green_a['budget_consumed_frac']:.0f}")
print(f"\n=== AZURE workload + real carbon ===")
print(row("Baseline",az_base)); print(row("GREB-Energy",az_green,az_gd)); print(row("GREB-Carbon",az_gca,az_cd))
print(f"\n=== STATIC BASELINE SWEEP ===")
for s in static: print(f"U_base={s['U_base']:.2f}  base_bud={s['base_budget_pct']:.1f}%  GREB_saved={s['greb_energy_saved_pct']:.1f}%  GREB_bud={s['greb_budget_pct']:.1f}%  GREBvsU0.55base={s['greb_vs_U055base_energy_pct']:.1f}%")
print(f"\n=== TAIL (M/G/1) SENSITIVITY ===")
for t in tail: print(f"cv={t['cv']:.2f} k_eff={t['kappa_eff']:.1f} U*cor={t['u_star_corrected']:.3f} base_bud={t['baseline_budget_pct']:.1f}% mismatch_bud={t['mismatch_budget_pct']:.1f}% mismatch_SLO={t['mismatch_adherence_pct']:.4f}% matched_saved={t['matched_energy_saved_pct']:.1f}%")
print(f"\n=== BURST ===")
print(burst)
print(f"\nruntime={runtime:.2f}s")
