"""Generate the 4 paper figures (300 dpi) + results table CSV from sim outputs."""
import json, numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from greb_sim import Config, latency_cdf

plt.rcParams.update({
    "font.size": 8, "axes.titlesize": 9, "axes.labelsize": 8,
    "xtick.labelsize": 7.5, "ytick.labelsize": 7.5, "legend.fontsize": 7,
    "figure.dpi": 300, "savefig.dpi": 300, "axes.grid": True,
    "grid.alpha": 0.3, "grid.linewidth": 0.5, "lines.linewidth": 1.3,
    "font.family": "serif",
})
C = {"base": "#5B6B7B", "green": "#2E8B57", "gca": "#1F6FB2",
     "budget": "#C0392B", "accent": "#E08A1E"}

cfg = Config()
R = json.load(open("out/results.json"))
df = pd.read_parquet("out/series.parquet")
EB = cfg.EB
wins_per_day = 24 * 60
df["day_f"] = df["window"] / wins_per_day

# ---------------------------------------------------------------- Fig 1: burn-down
def consumed_frac(pv_col):
    viol = (df[pv_col] * df["N"]).cumsum()
    req = df["N"].cumsum()
    return (viol / req) / EB * 100.0   # % of error budget consumed

fig, ax = plt.subplots(figsize=(3.3, 2.5), constrained_layout=True)
ax.plot(df["day_f"], consumed_frac("base_pv"), color=C["base"], label="Baseline")
ax.plot(df["day_f"], consumed_frac("green_pv"), color=C["green"], label="GREB-Energy")
ax.plot(df["day_f"], consumed_frac("gca_pv"), color=C["gca"], label="GREB-Carbon")
ax.axhline(100, color=C["budget"], ls="--", lw=1.0, label="Budget limit")
ax.set_xlabel("Time (days)")
ax.set_ylabel("Error budget consumed (%)")
ax.set_ylim(0, 112)
ax.set_xlim(0, cfg.days)
ax.legend(loc="upper left", framealpha=0.9, ncol=1)
fig.savefig("out/fig1_burndown.png", bbox_inches="tight")
plt.close(fig)

# ------------------------------------------------- Fig 2: energy saved vs headroom
sweep = pd.DataFrame(R["sweep"])
fig, ax = plt.subplots(figsize=(3.3, 2.5), constrained_layout=True)
x = sweep["budget_consumed_frac"] * 100.0
ax.plot(x, sweep["energy_saved_pct"], "-o", ms=3.5, color=C["green"],
        label="GREB-Energy")
# mark operating point (aggressiveness=1.0)
opx = R["green"]["budget_consumed_frac"] * 100.0
opy = R["green_delta"]["energy_saved_pct"]
ax.plot([opx], [opy], marker="*", ms=11, color=C["budget"], ls="none",
        label="Operating point", zorder=5)
ax.set_xlabel("Error budget spent (% of EB)")
ax.set_ylabel("Energy saved vs. baseline (%)")
ax.set_xlim(0, max(x) * 1.05)
ax.set_ylim(0, max(sweep["energy_saved_pct"]) * 1.28)
ax.legend(loc="upper left", framealpha=0.9)
fig.savefig("out/fig2_energy_vs_headroom.png", bbox_inches="tight")
plt.close(fig)

# -------------------------------------------------------- Fig 3: latency CDF (tail)
util_base = df["base_util"].to_numpy()
util_green = df["green_util"].to_numpy()
N = df["N"].to_numpy()
grid = np.linspace(0, 2.4 * cfg.tau, 500)
sb = {"util": util_base}; sg = {"util": util_green}
xb, Fb = latency_cdf(sb, N, cfg, grid=grid)
xg, Fg = latency_cdf(sg, N, cfg, grid=grid)
fig, ax = plt.subplots(figsize=(3.3, 2.5), constrained_layout=True)
ax.plot(xb, Fb, color=C["base"], label="Baseline")
ax.plot(xg, Fg, color=C["green"], label="GREB-Energy")
ax.axvline(cfg.tau * 1000, color=C["budget"], ls="--", lw=1.0,
           label=f"SLO threshold ({int(cfg.tau*1000)} ms)")
ax.set_xlabel("Latency (ms)")
ax.set_ylabel("CDF  P(latency $\\leq$ x)")
ax.set_xlim(0, grid.max() * 1000)
ax.set_ylim(0.90, 1.0005)   # zoom the tail where the SLO lives
ax.legend(loc="lower right", framealpha=0.9)
fig.savefig("out/fig3_latency_cdf.png", bbox_inches="tight")
plt.close(fig)

# ------------------------------------------------------- Fig 4: safety (per-day rate)
daily = df.groupby(df["window"] // wins_per_day).apply(
    lambda g: pd.Series({
        "green": (g["green_pv"] * g["N"]).sum() / g["N"].sum(),
        "gca": (g["gca_pv"] * g["N"]).sum() / g["N"].sum(),
        "base": (g["base_pv"] * g["N"]).sum() / g["N"].sum(),
    }), include_groups=False)
days = np.arange(len(daily)) + 1
fig, ax = plt.subplots(figsize=(3.3, 2.5), constrained_layout=True)
w = 0.4
ax.bar(days - w/2, daily["green"] * 1e3, width=w, color=C["green"], label="GREB-Energy")
ax.bar(days + w/2, daily["gca"] * 1e3, width=w, color=C["gca"], label="GREB-Carbon")
ax.axhline(EB * 1e3, color=C["budget"], ls="--", lw=1.1,
           label=f"SLO target ({EB*1e3:.0f}$\\times10^{{-3}}$)")
ax.set_xlabel("Day")
ax.set_ylabel("Violation rate ($\\times10^{-3}$)")
ax.set_xticks(days)
ax.set_xticklabels(days, rotation=0)
ax.set_ylim(0, EB * 1e3 * 1.35)
ax.legend(loc="upper right", framealpha=0.9, ncol=1)
fig.savefig("out/fig4_safety.png", bbox_inches="tight")
plt.close(fig)

# ---------------------------------------------------------------- Results table CSV
def row(name, agg, dl=None):
    return dict(
        Policy=name,
        Energy_kWh=round(agg["energy_kwh"], 1),
        CO2e_kg=round(agg["co2_kg"], 1),
        SLO_adherence_pct=round(agg["slo_adherence"] * 100, 4),
        Budget_consumed_pct=round(agg["budget_consumed_frac"] * 100, 1),
        Mean_util=round(agg["mean_util"], 3),
        Energy_saved_pct=(round(dl["energy_saved_pct"], 1) if dl else 0.0),
        CO2e_saved_pct=(round(dl["co2_saved_pct"], 1) if dl else 0.0),
    )
tbl = pd.DataFrame([
    row("Baseline", R["baseline"]),
    row("GREB-Energy", R["green"], R["green_delta"]),
    row("GREB-Carbon", R["green_carbon"], R["green_carbon_delta"]),
])
tbl.to_csv("out/results_table.csv", index=False)
print(tbl.to_string(index=False))
print("\nFigures + table written to out/")
