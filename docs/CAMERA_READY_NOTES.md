# Camera-Ready Notes — "Green Error Budgets" (ACCEPTED, ACC-CR, 4.0/5.0)

Round-2 review: **ACCEPT** with minor editorial polish only (no new experiments).
All checklist items are handled below. Numbers, figures, and the notebook are
unchanged from the accepted revision; this round is prose/format polish.

## Editorial checklist — status
1. **Inline meta-text / typos**
   - *"Answering a reviewer question: the 7.5% (vs. 8.8%)…"* → **rephrased** to
     *"The 7.5% (vs. 8.8%) energy figure arises because…"* (now seamless prose).
   - *"cuts energy **ene** from 13866.3…"* and *"expected violations stay **bour**
     bounded"* → **not present in the source**; these are two-column
     text-extraction artifacts (the extractor merges the left/right columns).
     Verified: `pdftotext` returns the words intact. As a mitigation, the PDF now
     embeds **ToUnicode CMaps** (`glyphtounicode` + `\pdfgentounicode=1`) so
     copy/extraction is clean for reviewer tools too.
   - *Missing bullet on 2nd contribution item* → **all three bullets render**
     (confirmed visually and in the text layer); also a column-reflow artifact.
2. **Equation formatting & labels**
   - Eq. (1) renders μ, τ, and e^(−κ(1−u_t)) correctly (verified visually and via
     `pdftotext`: `Pr[latency > τ] = e−κ(1−ut)`); ToUnicode now embedded.
   - **Table III tightened**: shorter headers (`U*_corr`, `Budget`, `Saved`),
     reduced `\tabcolsep`; the long descriptions moved into the caption.
3. **Artifact link** — the statement now points to a single, easy-to-edit macro
   `\artifacturl` (top of the `.tex`, marked `% TODO (camera-ready)`), currently
   `https://github.com/USER/green-error-budgets`.
   **➜ You must replace this with the real public GitHub/Zenodo URL before
   submitting the de-anonymized camera-ready.**

## Format still compliant
6 pages (4–8 limit); PDF/A-1b (ISO 19005-1); all fonts embedded; no
links/bookmarks; US Letter. Rebuild with `paper/build_pdfa.sh`.

## Two author actions left for camera-ready
1. **Fill the author block** (and `greb_sustech2027.xmpdata`) and de-anonymize —
   author order must match EDAS.
2. **Set `\artifacturl`** to the permanent public repository URL.

(Reminder, as before: for the official IEEE Xplore build, swap the bundled
IEEEtran v1.7a for the current official IEEEtran.)
