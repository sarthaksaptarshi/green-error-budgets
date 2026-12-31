# IEEE SusTech — Submission Checklist (EDAS)

Prepared against the SusTech submission instructions and the official
`sustech_usltr_format` template. This is a **regular paper** (4–8 pp).

> **Status: ACCEPTED** (peer review Round 2 — ACC-CR, 4.0/5.0, minor editorial
> polish only). Remaining author actions for the de-anonymized camera-ready:
> (1) fill the author block + `.xmpdata`; (2) set `\artifacturl` to the real
> public repo URL. See `CAMERA_READY_NOTES.md`.

## Format compliance — verified on `paper/greb_sustech2027.pdf`
| Requirement | Status |
|---|---|
| IEEE two-column, 10-pt, single-spaced (IEEEtran `conference`) | ✅ |
| US-Letter page size (612×792 pt) | ✅ |
| Length 4–8 pages incl. refs/figures/tables | ✅ 6 pages |
| **PDF/A (ISO 19005-1 → PDF/A-1b)** | ✅ `pdfaid:part=1, conformance=B`, OutputIntent+ICC embedded |
| All fonts embedded | ✅ 21/21 embedded, 0 non-embedded |
| No copyright footer on page 1 | ✅ none present |
| No bookmarks | ✅ outlines removed |
| No hyperlinks | ✅ 0 link annotations |
| No symbols/special characters/math in **title** and **abstract** | ✅ abstract reworded (“8.8 percent”, “12.6 billion”, “1.2 times”) |
| Recommended EDAS margin overrides (`\CLASSINPUTtop/bottomtextmargin`) | ✅ added before `\documentclass` |
| Premise / Process / Outcome / Conclusion structure | ✅ Intro→Model/Method/Setup→Results→Conclusion |
| Figure captions below figures; table head above table; “Fig. n” / “(n)” style | ✅ |

Rebuild after any edit: `cd paper && ./build_pdfa.sh` (runs pdflatex×2 + bibtex,
then `postprocess_pdfa.py` to strip links/bookmarks). PDF/A-1b forbids
transparency, so keep figure PNGs opaque (no alpha) — they already are.

## EDAS registration fields

**Title:** Green Error Budgets: Converting Unused SLO Headroom into Energy
Savings in Site Reliability Engineering

**Summary / abstract (~95 words, plain text for the EDAS field):**
> Site Reliability Engineering governs service risk with error budgets: the
> small fraction of requests a service level objective permits to fail. In
> practice this budget is routinely under-spent, leaving large, idle reliability
> margins. We introduce the Green Error Budget (GREB), an SRE construct that
> deliberately spends unused error-budget and latency headroom as energy
> reduction through right-sizing, while a formal guardrail keeps the expected
> violation rate within the remaining budget. Evaluated on the real Google
> ClusterData2019 workload and the measured NESO carbon-intensity series, GREB
> cuts energy and carbon by 8.8 percent at 99.97 percent SLO adherence. GREB
> bridges reliability governance and sustainability.

**Keywords:** site reliability engineering; error budget; service level
objective; energy efficiency; carbon-aware computing; autoscaling; right-sizing;
sustainable computing

**Suggested topic:** Green Computing and Climate-aware ICT Infrastructure.

## Before you upload — author actions
1. **Author block + author order** must match EDAS exactly (add all co-authors in
   EDAS; order cannot change after review). Fill the placeholder author block in
   `greb_sustech2027.tex` and `greb_sustech2027.xmpdata`.
2. **Patent reference** (US12,511,187 B1) was **removed** during revision (title
   unverifiable; avoids a double-blind concern). Reinstate with the verified title
   for camera-ready if you want the self-citation.
3. **Confirm the correct EDAS site/year.** The provided instructions reference
   *SusTech 2026* and `edas.info/N35933`; this manuscript targets **SusTech
   2027**. Use the 2027 edition’s EDAS submission link.
4. **IEEEtran version.** A bundled `IEEEtran.cls` (v1.7a) is included so the PDF
   builds anywhere; for camera-ready, build with the official current IEEEtran
   (IEEE / Overleaf) and rebuild the PDF/A.
5. **Optional independent PDF/A validation.** This package self-verifies PDF/A-1b
   markers (pikepdf); if you want a third-party check, run veraPDF, or use the
   converter the instructions list (pdfforge) as a fallback.
6. **Copyright:** file the IEEE copyright form in EDAS when uploading the final
   manuscript.
