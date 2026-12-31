"""
Green Error Budget (GREB) simulation core.

Shared, deterministic, vectorized simulation used BOTH to generate the paper's
numbers/figures (run locally) and inside the Kaggle notebook. Headline results
come from a seeded synthetic workload model (a controlled simulation study);
real open traces (Azure/Google/NESO) are optional drop-in inputs.

License of this code: MIT (author's own).
"""
from __future__ import annotations
import numpy as np
import pandas as pd
from dataclasses import dataclass, asdict

# ----------------------------------------------------------------------------
# Configuration
# ----------------------------------------------------------------------------
@dataclass
class Config:
    seed: int = 20270115
    days: int = 14
    minutes_per_window: int = 1          # 1-min windows
    mu: float = 88.0                     # per-replica service rate [req/s]
    tau: float = 0.25                    # latency SLO threshold [s]
    slo_target: float = 0.999            # fraction of requests under tau
    U_base: float = 0.55                 # baseline autoscaler target utilization
    n_min: int = 5
    n_max: int = 400
    lam_base: float = 5200.0             # mean arrival rate [req/s]
    diurnal_amp: float = 0.42
    weekend_factor: float = 0.72
    noise_sigma: float = 0.08            # lognormal multiplicative noise
    P_idle: float = 120.0                # per-replica idle power [W]
    P_peak: float = 250.0                # per-replica peak power [W]
    ci_mean: float = 255.0               # grid carbon intensity mean [gCO2e/kWh]
    ci_amp: float = 95.0                 # diurnal CI swing
    budget_safety: float = 1.0           # alpha: per-window viol cap = alpha*EB

    @property
    def n_windows(self) -> int:
        return self.days * 24 * 60 // self.minutes_per_window

    @property
    def dt_h(self) -> float:
        return self.minutes_per_window * 60.0 / 3600.0  # window length in hours

    @property
    def EB(self) -> float:
        return 1.0 - self.slo_target

    @property
    def kappa(self) -> float:
        # dimensionless SLO tightness = tau * mu
        return self.tau * self.mu

    @property
    def U_star(self) -> float:
        # guardrail utilization: p_viol(U*) == alpha*EB  (Eq. 5)
        return float(1.0 + np.log(self.budget_safety * self.EB) / self.kappa)


# ----------------------------------------------------------------------------
# Workload + carbon-intensity generation (vectorized, seeded)
# ----------------------------------------------------------------------------
def generate_inputs(cfg: Config):
    rng = np.random.default_rng(cfg.seed)
    W = cfg.n_windows
    t = np.arange(W)
    minutes_per_day = 24 * 60 // cfg.minutes_per_window
    time_of_day = (t % minutes_per_day) / minutes_per_day          # [0,1)
    day_index = (t // minutes_per_day)
    is_weekend = ((day_index % 7) >= 5).astype(np.float32)

    # Diurnal arrival pattern: peak ~mid-afternoon (phase 0.42)
    diurnal = 1.0 + cfg.diurnal_amp * np.sin(2 * np.pi * (time_of_day - 0.20))
    weekly = np.where(is_weekend > 0, cfg.weekend_factor, 1.0)
    noise = rng.lognormal(mean=0.0, sigma=cfg.noise_sigma, size=W)
    lam = (cfg.lam_base * diurnal * weekly * noise).astype(np.float32)  # req/s

    # Requests per window (count) for budget accounting
    N = (lam * (cfg.minutes_per_window * 60.0)).astype(np.float64)

    # Carbon intensity: higher in evening, dip midday (solar). Phase offset vs load.
    ci = (cfg.ci_mean
          + cfg.ci_amp * np.sin(2 * np.pi * (time_of_day - 0.62))
          + rng.normal(0, 8.0, size=W)).astype(np.float32)
    ci = np.clip(ci, 80.0, None)
    return lam, N, ci, time_of_day.astype(np.float32), day_index.astype(np.int32)


# ----------------------------------------------------------------------------
# Physical models (vectorized)
# ----------------------------------------------------------------------------
def p_violation(util: np.ndarray, kappa: float) -> np.ndarray:
    """P(latency > tau) under per-replica M/M/1 tail = exp(-kappa*(1-util)).
    Saturated (util>=1) -> 1.0."""
    util = np.asarray(util, dtype=np.float64)
    safe = np.clip(1.0 - util, 0.0, None)
    pv = np.exp(-kappa * safe)
    pv = np.where(util >= 1.0, 1.0, pv)
    return pv

def replica_power(util: np.ndarray, cfg: Config) -> np.ndarray:
    """Linear (energy-proportional) power model P(u)=P_idle+(P_peak-P_idle)*u."""
    u = np.clip(util, 0.0, 1.0)
    return cfg.P_idle + (cfg.P_peak - cfg.P_idle) * u


# ----------------------------------------------------------------------------
# Controllers
# ----------------------------------------------------------------------------
def baseline_replicas(lam, cfg: Config):
    n = np.ceil(lam / (cfg.mu * cfg.U_base))
    return np.clip(n, cfg.n_min, cfg.n_max).astype(np.int32)

def run_policy(lam, N, ci, cfg: Config, mode="baseline", aggressiveness=1.0,
               kappa=None, u_star=None):
    """
    mode in {baseline, green, green_carbon}.
    aggressiveness in [0,1] scales how far toward U* the controller may push.
    kappa   : effective SLO-tightness for the violation tail (default cfg.kappa).
              For an M/G/1 heavy-tail study pass kappa_eff = cfg.kappa*2/(1+cv^2).
    u_star  : guardrail utilization cap the CONTROLLER uses (default cfg.U_star).
              Pass a mismatched value to model a controller tuned for the wrong
              tail (e.g. M/M/1 guardrail applied to a heavier-tailed service).
    Returns per-window arrays + aggregate dict.
    """
    W = len(lam)
    kappa = cfg.kappa if kappa is None else kappa
    EB = cfg.EB
    U_star = cfg.U_star if u_star is None else u_star
    U_cap = cfg.U_base + aggressiveness * (U_star - cfg.U_base)

    n = np.empty(W, dtype=np.int32)
    util = np.empty(W, dtype=np.float64)
    pv = np.empty(W, dtype=np.float64)

    if mode == "baseline":
        n = baseline_replicas(lam, cfg)
        util = lam / (cfg.mu * n)
        pv = p_violation(util, kappa)
    else:
        # carbon normalization in [floor,1]
        ci_norm = (ci - ci.min()) / (ci.max() - ci.min() + 1e-9)
        ci_weight = 0.35 + 0.65 * ci_norm   # floor 0.35 so some throttle always
        # Sequential budget feedback over a FIXED, small window count (O(W)).
        cum_viol = 0.0
        cum_req = 0.0
        for t in range(W):
            if cum_req <= 0:
                r = 1.0
            else:
                b = cum_viol / cum_req                 # consumed budget (Eq.2)
                r = max(0.0, (EB - b) / EB)             # normalized headroom (Eq.3)
            spend = r if mode == "green" else r * float(ci_weight[t])
            U_g = cfg.U_base + spend * (U_cap - cfg.U_base)   # Eq.4
            U_g = min(U_g, U_star)                             # guardrail (Eq.5)
            nt = int(np.ceil(lam[t] / (cfg.mu * U_g)))
            nt = max(cfg.n_min, min(cfg.n_max, nt))
            ut = lam[t] / (cfg.mu * nt)
            pvt = float(np.exp(-kappa * max(0.0, 1.0 - ut)))
            n[t] = nt; util[t] = ut; pv[t] = pvt
            cum_viol += pvt * N[t]
            cum_req += N[t]

    # Energy + carbon (vectorized)
    pwr = replica_power(util, cfg)                 # W per replica
    energy_wh = n * pwr * cfg.dt_h                 # Wh per window
    energy_kwh = energy_wh / 1000.0
    co2_kg = energy_kwh * ci / 1000.0              # (kWh * gCO2/kWh)/1000 = kg
    viol = pv * N

    agg = dict(
        mode=mode, aggressiveness=float(aggressiveness),
        energy_kwh=float(energy_kwh.sum()),
        co2_kg=float(co2_kg.sum()),
        total_requests=float(N.sum()),
        total_violations=float(viol.sum()),
        viol_rate=float(viol.sum() / N.sum()),
        slo_adherence=float(1.0 - viol.sum() / N.sum()),
        budget_consumed_frac=float((viol.sum() / N.sum()) / EB),
        replica_hours=float((n * cfg.dt_h).sum()),
        mean_replicas=float(n.mean()),
        mean_util=float((util * N).sum() / N.sum()),  # request-weighted
    )
    series = dict(n=n, util=util, pv=pv, energy_kwh=energy_kwh,
                  co2_kg=co2_kg, viol=viol)
    return agg, series


def latency_cdf(series, N, cfg: Config, grid=None):
    """Request-weighted mixture CDF: F(x)=sum_t w_t (1-exp(-kappa_x)) where the
    per-window tail is exp(-(x/tau)*kappa*(1-util)). Returns (grid_ms, F)."""
    if grid is None:
        grid = np.linspace(0, 3.0 * cfg.tau, 400)  # seconds
    util = series["util"]
    w = N / N.sum()
    # per-window rate parameter for exponential sojourn: theta_t = mu*(1-util)
    theta = cfg.mu * np.clip(1.0 - util, 1e-6, None)   # 1/s
    # F(x) = sum_t w_t * (1 - exp(-theta_t * x))
    # vectorize over grid
    E = np.exp(-np.outer(grid, theta))         # [G, W]
    F = 1.0 - (E * w).sum(axis=1)
    return grid * 1000.0, F                    # ms


if __name__ == "__main__":
    import json, time, gc, os
    os.makedirs("out", exist_ok=True)
    cfg = Config()
    print(f"[cfg] windows={cfg.n_windows} EB={cfg.EB:.1e} kappa={cfg.kappa:.1f} "
          f"U*={cfg.U_star:.3f}")
    t0 = time.time()
    lam, N, ci, tod, didx = generate_inputs(cfg)
    base_agg, base_s = run_policy(lam, N, ci, cfg, "baseline")
    green_agg, green_s = run_policy(lam, N, ci, cfg, "green", aggressiveness=1.0)
    gca_agg, gca_s = run_policy(lam, N, ci, cfg, "green_carbon", aggressiveness=1.0)

    def deltas(p, b):
        return dict(
            energy_saved_kwh=b["energy_kwh"] - p["energy_kwh"],
            energy_saved_pct=100 * (1 - p["energy_kwh"] / b["energy_kwh"]),
            co2_saved_kg=b["co2_kg"] - p["co2_kg"],
            co2_saved_pct=100 * (1 - p["co2_kg"] / b["co2_kg"]),
            replica_hours_saved_pct=100 * (1 - p["replica_hours"] / b["replica_hours"]),
        )
    green_d = deltas(green_agg, base_agg)
    gca_d = deltas(gca_agg, base_agg)

    # Sweep aggressiveness for energy-vs-headroom curve
    sweep = []
    for a in np.linspace(0, 1, 11):
        ag, _ = run_policy(lam, N, ci, cfg, "green", aggressiveness=float(a))
        sweep.append(dict(a=float(a),
                          budget_consumed_frac=ag["budget_consumed_frac"],
                          energy_saved_pct=100 * (1 - ag["energy_kwh"] / base_agg["energy_kwh"]),
                          co2_saved_pct=100 * (1 - ag["co2_kg"] / base_agg["co2_kg"]),
                          viol_rate=ag["viol_rate"]))

    runtime = time.time() - t0
    out = dict(config=asdict(cfg),
               derived=dict(EB=cfg.EB, kappa=cfg.kappa, U_star=cfg.U_star,
                            n_windows=cfg.n_windows),
               baseline=base_agg, green=green_agg, green_carbon=gca_agg,
               green_delta=green_d, green_carbon_delta=gca_d,
               sweep=sweep, runtime_s=runtime)
    with open("out/results.json", "w") as f:
        json.dump(out, f, indent=2)

    # Save per-window CSV (downsampled hourly for size) + full series as parquet
    df = pd.DataFrame(dict(
        window=np.arange(cfg.n_windows), tod=tod, day=didx, lam=lam, N=N, ci=ci,
        base_n=base_s["n"], base_util=base_s["util"], base_pv=base_s["pv"],
        base_kwh=base_s["energy_kwh"], base_co2=base_s["co2_kg"],
        green_n=green_s["n"], green_util=green_s["util"], green_pv=green_s["pv"],
        green_kwh=green_s["energy_kwh"], green_co2=green_s["co2_kg"],
        gca_n=gca_s["n"], gca_util=gca_s["util"], gca_pv=gca_s["pv"],
        gca_kwh=gca_s["energy_kwh"], gca_co2=gca_s["co2_kg"],
    ))
    df.to_parquet("out/series.parquet", index=False)

    print(json.dumps({k: out[k] for k in
          ["baseline", "green", "green_carbon", "green_delta", "green_carbon_delta"]},
          indent=2))
    print(f"[done] runtime={runtime:.2f}s")
    del df; gc.collect()
