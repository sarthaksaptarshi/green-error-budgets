"""Regenerate the 4 paper figures from the REAL Google-2019-driven run."""
import os; os.makedirs("out", exist_ok=True)
import json, numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from greb_sim import Config, latency_cdf

plt.rcParams.update({"font.size":8,"axes.titlesize":9,"axes.labelsize":8,
    "xtick.labelsize":7.5,"ytick.labelsize":7.5,"legend.fontsize":7,
    "figure.dpi":300,"savefig.dpi":300,"axes.grid":True,"grid.alpha":0.3,
    "grid.linewidth":0.5,"lines.linewidth":1.3,"font.family":"serif"})
C = {"base":"#5B6B7B","green":"#2E8B57","gca":"#1F6FB2","budget":"#C0392B","accent":"#E08A1E"}

cfg = Config(days=28, minutes_per_window=5)
R = json.load(open("out/results_rev.json"))
df = pd.read_parquet("out/series_rev.parquet")
EB = cfg.EB; wpd = 24*60//cfg.minutes_per_window   # 288
df["day_f"] = df["window"]/wpd

# Fig 1 burn-down
def consumed(col): return (df[col]*df["N"]).cumsum()/df["N"].cumsum()/EB*100.0
fig,ax=plt.subplots(figsize=(3.3,2.5),constrained_layout=True)
ax.plot(df["day_f"],consumed("base_pv"),color=C["base"],label="Baseline")
ax.plot(df["day_f"],consumed("green_pv"),color=C["green"],label="GREB-Energy")
ax.plot(df["day_f"],consumed("gca_pv"),color=C["gca"],label="GREB-Carbon")
ax.axhline(100,color=C["budget"],ls="--",lw=1.0,label="Budget limit")
ax.set_xlabel("Time (days)"); ax.set_ylabel("Error budget consumed (%)")
ax.set_ylim(0,112); ax.set_xlim(0,cfg.days); ax.legend(loc="upper left",framealpha=0.9)
fig.savefig("out/fig1.png",bbox_inches="tight"); plt.close(fig)

# Fig 2 energy vs headroom
sw=pd.DataFrame(R["sweep"]); x=sw["budget_consumed_frac"]*100
fig,ax=plt.subplots(figsize=(3.3,2.5),constrained_layout=True)
ax.plot(x,sw["energy_saved_pct"],"-o",ms=3.5,color=C["green"],label="GREB-Energy")
ax.plot([R["green"]["budget_consumed_frac"]*100],[R["green_delta"]["energy_saved_pct"]],
        marker="*",ms=11,color=C["budget"],ls="none",label="Operating point",zorder=5)
ax.set_xlabel("Error budget spent (% of EB)"); ax.set_ylabel("Energy saved vs. baseline (%)")
ax.set_xlim(0,x.max()*1.05); ax.set_ylim(0,sw["energy_saved_pct"].max()*1.28)
ax.legend(loc="upper left",framealpha=0.9)
fig.savefig("out/fig2.png",bbox_inches="tight"); plt.close(fig)

# Fig 3 latency CDF
grid=np.linspace(0,2.4*cfg.tau,500)
xb,Fb=latency_cdf({"util":df["base_util"].to_numpy()},df["N"].to_numpy(),cfg,grid)
xg,Fg=latency_cdf({"util":df["green_util"].to_numpy()},df["N"].to_numpy(),cfg,grid)
fig,ax=plt.subplots(figsize=(3.3,2.5),constrained_layout=True)
ax.plot(xb,Fb,color=C["base"],label="Baseline")
ax.plot(xg,Fg,color=C["green"],label="GREB-Energy")
ax.axvline(cfg.tau*1000,color=C["budget"],ls="--",lw=1.0,label=f"SLO threshold ({int(cfg.tau*1000)} ms)")
ax.set_xlabel("Latency (ms)"); ax.set_ylabel("CDF  P(latency $\\leq$ x)")
ax.set_xlim(0,grid.max()*1000); ax.set_ylim(0.90,1.0005); ax.legend(loc="lower right",framealpha=0.9)
fig.savefig("out/fig3.png",bbox_inches="tight"); plt.close(fig)

# Fig 4 safety (per-day)
daily=df.groupby(df["window"]//wpd).apply(lambda g: pd.Series({
    "green":(g["green_pv"]*g["N"]).sum()/g["N"].sum(),
    "gca":(g["gca_pv"]*g["N"]).sum()/g["N"].sum()}),include_groups=False)
d=np.arange(len(daily))+1; w=0.42
fig,ax=plt.subplots(figsize=(3.3,2.5),constrained_layout=True)
ax.bar(d-w/2,daily["green"]*1e3,width=w,color=C["green"],label="GREB-Energy")
ax.bar(d+w/2,daily["gca"]*1e3,width=w,color=C["gca"],label="GREB-Carbon")
ax.axhline(EB*1e3,color=C["budget"],ls="--",lw=1.1,label=f"SLO target ({EB*1e3:.0f}$\\times10^{{-3}}$)")
ax.set_xlabel("Day"); ax.set_ylabel("Violation rate ($\\times10^{-3}$)")
ax.set_xticks(range(1,cfg.days+1,3)); ax.set_ylim(0,EB*1e3*1.35); ax.legend(loc="upper right",framealpha=0.9)
fig.savefig("out/fig4.png",bbox_inches="tight"); plt.close(fig)

print("real figures -> out/fig1..4.png")

# Flatten to opaque RGB for PDF/A-1b (no transparency)
from PIL import Image
for i in (1,2,3,4):
    f=f"out/fig{i}.png"; im=Image.open(f)
    if im.mode in ("RGBA","LA","P"):
        im=im.convert("RGBA"); bg=Image.new("RGB",im.size,(255,255,255)); bg.paste(im,mask=im.split()[-1]); bg.save(f,"PNG")
    else: im.convert("RGB").save(f,"PNG")
print("figs flattened (opaque RGB)")
