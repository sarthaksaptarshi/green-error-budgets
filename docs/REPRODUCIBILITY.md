# Reproducibility Checklist — Green Error Budgets (IEEE SusTech 2027)

This package is self-consistent: every number, figure, and table in the
manuscript is produced by the companion notebook. **The default run pulls a real
CC-BY trace** (Google ClusterData2019) and regenerates the paper's results; a
seeded synthetic workload is retained as an offline cross-check.

---

## 1. Determinism & seeds
| Item | Value |
|---|---|
| Global seed | `20270115` (NumPy global RNG **and** each `default_rng`) |
| RNG usage | Only inside seeded generators / synthetic carbon series |
| Idempotent | Re-running yields identical results; intermediates cached as parquet |
| Controller | Classical/analytical (no ML, no stochastic training) |

## 2. Datasets, slugs & licenses
**Default (real data).** The notebook pulls, over HTTPS from GitHub:

- **Google ClusterData2019 instance usage** — datacenter-wide average CPU
  utilization, 5-min resolution, 1 month (8,064 rows), column `avg_cpu`.
- File: `google2019/instance_usage_grouped_300_seconds_month.csv`
- Repo: `github.com/alejandrofdez-us/DataCenter-Traces-Datasets`
  (Zenodo DOI `10.5281/zenodo.14564847`) — **License: CC-BY-4.0**
- Upstream: `github.com/google/cluster-data` (CC-BY-4.0).

`license_check()` asserts every registered source is `CC0 / CC-BY / Open` and
rejects anything else. The notebook also pulls the **real GB carbon-intensity series** (NESO / National
Grid ESO Carbon Intensity API, CC-BY; `actual` column), via the open mirror
`github.com/OSUKED/CIDataPortal` (`data/national_emissions.csv`), taking a 28-day
2019 span resampled to 5-minute windows. Additional registered sources:

| Role | Source | Identifier | License |
|---|---|---|---|
| Workload (2nd trace) | Azure VM (via DataCenter-Traces-Datasets) | `alejandrofdez-us/DataCenter-Traces-Datasets` `azure_v2/` | CC-BY-4.0 |
| Carbon intensity | GB grid (NESO) | `carbonintensity.org.uk`; mirror `OSUKED/CIDataPortal` | CC-BY-4.0 |

**On Kaggle:** enable **Settings → Internet: On** for the direct pull, *or*
attach the dataset as an input (the loader auto-detects
`*300_seconds_month*.csv`). With neither, it falls back to the seeded synthetic
workload and prints a warning. Set `USE_SYNTHETIC = True` (Step 0) to force the
offline cross-check.

**What is real vs. modeled.** The *workload* (demand curve) is the real Google
trace. *Carbon intensity* is a synthetic diurnal series (a matched CC-BY grid
trace can be substituted). Latency and power are standard analytical models
(M/M/1 tail; linear energy-proportional power) applied on top.

## 3. Resource budget (Kaggle CPU free tier: ~13 GB RAM, CPU only)
| Control | Implementation |
|---|---|
| Efficient I/O | `pd.read_csv(usecols=[...], dtype=float32)`; no full-table load |
| dtype downcast | `float32`/`int32` for series columns (full precision kept for `pv`, `N`) |
| Horizon cap | Fixed window count (8,064 real / 20,160 synthetic); resampled, not unbounded |
| Vectorization | All physics/energy/CDF vectorized; only an `O(W)` budget-feedback pass over the fixed window count |
| Memory hygiene | `del` + `gc.collect()`; shape + MB printed per step |
| Caching | `inputs.parquet`, `series.parquet` → `/kaggle/working` |
| Installs | Guarded; only `pyarrow` if absent |

## 4. Measured runtime & memory (real-trace run, single CPU, local reference)
| Step | Wall-clock |
|---|---|
| Step 0 license check | 0.000 s |
| Step 1 inputs (incl. trace pull) | 0.663 s |
| Step 3 simulate (+ 11-point sweep) | 0.159 s |
| Step 4 figures + table | 0.484 s |
| Step 5 export | 0.001 s |
| **Total compute** | **~1.31 s** |
| **Peak RAM** | **271 MB** (vs. 13 GB cap) |
| Windows / requests | 8,064 / 1.258×10¹⁰ |

Deterministic across runs; far under the 1-hour target.

## 5. Output artifacts (`/kaggle/working`)
`results.json`, `results_table.csv`, `repro_summary.json`,
`inputs.parquet`, `series.parquet`, and four 300-dpi figures
(`fig1_burndown.png`, `fig2_energy_vs_headroom.png`, `fig3_latency_cdf.png`,
`fig4_safety.png`).

## 6. Paper ↔ notebook mapping
| Paper object | Produced by |
|---|---|
| Table I | Step 4 → `results_table.csv` |
| Fig. 1–4 | Step 4 → `fig1..4_*.png` |
| Eqs. (1)–(7) | Steps 2–3 (`p_violation`, `run_policy`, `U_star`) |

## 7. Key reproduced values (real Google workload + real NESO carbon, 28 days)
| Policy | Energy (kWh) | CO₂e (kg) | SLO adherence | Budget consumed |
|---|---|---|---|---|
| Baseline | 13866.3 | 2972.3 | 99.9953 % | 4.7 % |
| GREB-Energy | 12647.3 (−8.8 %) | 2711.1 (−8.8 %) | 99.9662 % | 33.8 % |
| GREB-Carbon | 12829.3 (−7.5 %) | 2742.9 (−7.7 %) | 99.9747 % | 25.3 % |

Reproduced on the Azure VM trace (same relative savings). The seeded synthetic
cross-check matches to within 0.1 pp. All policies keep the realized violation
rate below `EB = 10⁻³` every day (Fig. 4), satisfying the guardrail.

**Revision analyses** (peer-review response) are reproduced by `revision_run.py`,
which regenerates Table II (static-baseline sweep), Table III (M/G/1 tail
sensitivity), the Azure multi-trace result, and the burst-injection check into
`out/results_rev.json`.
