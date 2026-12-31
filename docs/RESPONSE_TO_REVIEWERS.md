# Response to Reviewers — "Green Error Budgets" (Code: WA-MR)

We thank the reviewer for the careful, constructive review (confidence 4/5) and
the Weak/Conditional Accept. We have addressed every point. The headline change
is empirical: **all results are now driven by real, open CC-BY data** — the
Google ClusterData2019 workload *and* the measured NESO (National Grid ESO)
carbon-intensity series — reproduced on a **second real workload (Azure VM)**,
with **two new sensitivity studies** (static baseline; heavy-tailed latency) and
a **burst-injection analysis**. The paper is now 6 pages (within the 4–8 limit)
and remains PDF/A-1b with fonts embedded and no links/bookmarks.

Because the carbon series changed from synthetic to the real NESO trace, the
carbon numbers updated throughout (baseline carbon 3547.8 → 2972.3 kgCO₂e, mean
CI 255 → 214 gCO₂e/kWh). Energy and SLO results are essentially unchanged.

---

## A. Technical & methodological

**A1 — Table I value transposition (High).**
The submitted values were in fact consistent with Section VI (Baseline adherence
99.9953%, utilization rising 0.547 → 0.637); the appearance of a swap was a
column-alignment/reading artifact of centered columns. We have **reformatted
Table I with right-aligned numeric columns** and re-verified every cell against
the computed results (now on real carbon). Baseline/GREB-Energy/GREB-Carbon
adherence is 99.9953% / 99.9662% / 99.9747% and mean utilization 0.547 / 0.637 /
0.622, matching the text.

**A2 — Equation & notation rendering (High).**
The garbled characters ("p(u_t)=Pr[latency > ]…", "ι(req/s)") are **PDF
text-extraction artifacts**, not errors in the typeset output: the rendered
equations show the correct glyphs (service rate μ, threshold τ, decay κ). We
verified this on the compiled PDF. On α: the guardrail condition is **α ∈ (0,1]**
(we had written α ≤ 1); we now state this explicitly and note we use α = 1, with
**α < 1 reserving an explicit safety margin** — now cross-referenced from the new
heavy-tail analysis where it matters.

**A3 — Synthetic carbon-intensity series.**
Addressed directly. We **replaced the synthetic diurnal curve with the real,
measured NESO Carbon Intensity "actual" series** (CC-BY; a 28-day span, mean 214,
range 75–302 gCO₂e/kWh, half-hourly, linearly resampled to 5-minute windows).
All results, figures, Table I, and the carbon-efficiency claim are recomputed on
real carbon (the ratio is 1.17×, reported as "roughly 1.2×"). We also **added a
second real workload, the Azure VM trace**, which reproduces the 8.8% result —
now stated as a robustness check (savings derive from the utilization band, not
the demand shape).

**A4 — Burst risk & tail-latency model.**
Added a **heavy-tail (M/G/1) sensitivity** (new Table III) using a
Pollaczek–Khinchine correction κ_eff = κ·2/(1+Cv²), plus a **burst-injection
test**. Findings, stated honestly: (i) a controller tuned for M/M/1 **overruns**
under heavier tails (budget use 75% at Cv=1.25), and the nominal baseline itself
breaches at Cv=1.5 (218% of budget); (ii) recomputing the guardrail from the
measured tail (or using α<1) **restores per-window safety but shrinks savings**
(2.2% at Cv=1.25; ≈0 at Cv=1.5, where U\* < U_base). We now state that GREB's
savings are contingent on a genuinely SLO-compliant, light-tailed baseline and
that the controller must be parameterized with each service's measured tail.

**A5 — Static baseline comparison.**
Added a **static-baseline sweep** (new Table II) over U_base ∈ {0.50, 0.55, 0.60,
0.65}. This disentangles dynamic modulation from simply raising the set-point: a
static U_base=0.65 **already consumes 41.9% of the budget open-loop** with no
feedback, whereas GREB gates on remaining budget and reverts under pressure. The
distinction is safety, not just magnitude.

## B. Formatting, references & minor

**B1 — Incomplete Reference [4].**
**Removed** the unverifiable patent self-citation (and its one citing sentence),
per the reviewer's suggestion; this also avoids a double-blind concern. It can be
reinstated with the verified title for camera-ready if desired.

**B2 — Missing code/artifact link.**
Added an **"Artifact availability"** statement: the notebook (which pulls the
CC-BY traces directly), simulation code, figures, and a reproducibility checklist
are in an anonymized repository (link withheld for review) and will be released
openly on acceptance.

**B3 — Typographical consistency.**
Verified on the typeset PDF: the Contributions bullets all render with markers,
and "1.2×" renders correctly (both were extraction artifacts). Table I was
reformatted (A1). Equation placement was checked in the two-column flow.

## 5. Questions for the authors

**Q1 — Early budget exhaustion / oscillation near Day 1.**
The day-1 transient in Fig. 1 is a **small-denominator cumulative-average
effect**, not controller oscillation. Our burst test (3× one-hour spike on day 1)
drives the cumulative budget ratio to a transient peak of 90% before it relaxes
to 33.8% as the horizon accumulates; the guardrail holds per-window utilization
at ≤ U\* throughout and utilization returns monotonically to its nominal
trajectory. We note a **rolling budget window** would remove the transient in
deployment (now stated as future work).

**Q2 — Why GREB-Carbon 7.5% energy vs. 8.8% for GREB-Energy.**
Yes — it is attributable to the **lower effective utilization cap during cleaner
grid hours**: GREB-Carbon deliberately declines to spend headroom when each
avoided kWh removes little carbon, trading absolute energy savings for higher
carbon-per-budget efficiency (909 vs. 774 kgCO₂e per unit of EB). This is now
stated explicitly in the Carbon-awareness paragraph.

---

### Summary of changes
Real NESO carbon (Table I, all figures); Azure multi-trace; new Table II
(static-baseline sweep); new Table III (M/G/1 tail sensitivity); burst-injection
analysis; α ∈ (0,1] clarified; Ref [4] removed; artifact-availability statement
added; Table I re-aligned. Paper 5 → 6 pages; PDF/A-1b preserved.
