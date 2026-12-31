# Green Error Budgets: Converting Unused SLO Headroom into Energy Savings in SRE

Code, data pipeline, and manuscript for the IEEE SusTech paper **“Green Error
Budgets: Converting Unused SLO Headroom into Energy Savings in Site Reliability
Engineering.”**

GREB is an SRE construct that spends unused error-budget / latency headroom as
deliberate energy and carbon reduction (deeper right-sizing), subject to a formal
guardrail that keeps the expected SLO-violation rate within the remaining budget.

**Headline result** (real Google ClusterData2019 workload + measured NESO GB grid
carbon intensity, 28 days, 1.26×10¹⁰ requests): **−8.8 % energy and −8.8 % carbon
at 99.97 % SLO adherence**, using only 33.8 % of the error budget; reproduced on
the Azure VM trace. A carbon-aware variant is ~1.2× more carbon-efficient per unit
of budget.

## Repository layout
```
notebook/   greb_notebook.ipynb     # Kaggle/Jupyter notebook; pulls CC-BY data, reproduces Table I
src/        greb_sim.py             # simulation core (controllers, guardrail, energy/carbon models)
            real_run.py             # Google workload + real carbon run
            revision_run.py         # real carbon + Azure + static-baseline & M/G/1 tail sweeps + burst
            figs*.py                # figure/table generators
paper/      greb_sustech2027.tex    # IEEEtran source (+ refs.bib, xmpdata, build_pdfa.sh)
            greb_sustech2027.pdf     # compiled PDF/A-1b
            figures/                # fig1–fig4 (300 dpi)
results/    results_*.json          # computed results
docs/       REPRODUCIBILITY.md, RESPONSE_TO_REVIEWERS.md, CAMERA_READY_NOTES.md, SUBMISSION_CHECKLIST.md
```

## Reproduce the results
```bash
python -m pip install -r requirements.txt

# Headline numbers + Azure + sensitivity tables (pulls CC-BY data from GitHub):
cd src && python revision_run.py        # writes ../out or ./out: results_rev.json

# Or run the notebook end-to-end:
jupyter nbconvert --to notebook --execute notebook/greb_notebook.ipynb
```
Deterministic (seed `20270115`); CPU-only; ~1 s compute, <0.4 GB RAM. The scripts
download the open datasets once into `src/data_cache/`.

## Data (all CC-BY-4.0 — pulled at runtime, not redistributed here)
| Role | Source | License |
|---|---|---|
| Workload | Google ClusterData2019 instance usage, via `alejandrofdez-us/DataCenter-Traces-Datasets` (Zenodo `10.5281/zenodo.14564847`) | CC-BY-4.0 |
| Workload (2nd trace) | Azure VM, same repo (`azure_v2/`) | CC-BY-4.0 |
| Carbon intensity | NESO / National Grid ESO Carbon Intensity API, via `OSUKED/CIDataPortal` | CC-BY-4.0 |

## Build the paper (PDF/A-1b, EDAS-ready)
```bash
cd paper && ./build_pdfa.sh     # pdflatex×2 + bibtex (pdfx → PDF/A-1b) + link/bookmark stripper
```

## Citing
See `CITATION.cff`. After archiving on Zenodo, add the DOI badge here and set
`\artifacturl` in `paper/greb_sustech2027.tex` to the DOI.

## License
Code: MIT (see `LICENSE`). The manuscript text and figures are © the authors.
Datasets retain their upstream CC-BY-4.0 licenses and are not redistributed in
this repository.
