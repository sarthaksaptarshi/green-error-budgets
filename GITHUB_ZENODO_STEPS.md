# Publishing the artifact: GitHub → Zenodo DOI

This repo is ready to upload. Below are two ways to get it onto GitHub, then how
to archive it on Zenodo to mint a permanent DOI you can cite in the paper.

---

## Part 1 — Put the code on GitHub

Pick **one** of the two methods.

### Method A — Git on the command line (recommended)
Replace `<you>` with the GitHub account/org that will own the repo.

```bash
# 1. Unzip, then from the repo root:
cd green-error-budgets

# 2. Initialize and commit
git init
git add .
git commit -m "Initial release: Green Error Budgets (IEEE SusTech) code + paper"
git branch -M main

# 3. Create the empty repo on github.com first (UI: New repository,
#    name 'green-error-budgets', Public, do NOT add a README/license there),
#    then connect and push:
git remote add origin https://github.com/<you>/green-error-budgets.git
git push -u origin main
```

### Method B — GitHub web upload (no git)
1. github.com → **New repository** → name `green-error-budgets`, **Public**,
   leave "Add a README" unchecked → **Create**.
2. On the empty repo page → **uploading an existing file** → drag in the
   **contents** of the `green-error-budgets/` folder (not the folder itself) →
   **Commit changes**.

After either method, GitHub will show a **"Cite this repository"** button
(from `CITATION.cff`) automatically.

---

## Part 2 — Archive on Zenodo and get a DOI

Zenodo watches a GitHub repo and, each time you publish a **Release**, saves a
snapshot and issues a DOI. (A `.zenodo.json` is already included, so Zenodo will
pick up the title, authors, keywords, and MIT license automatically.)

1. Go to **https://zenodo.org** → **Log in** → choose **Log in with GitHub**
   (authorize Zenodo).
2. Top-right menu → **GitHub** (https://zenodo.org/account/settings/github/).
   Click **Sync** if the repo isn't listed, then flip the **toggle ON** next to
   `green-error-budgets`. (Do this *before* the next step.)
3. Back on GitHub, create a release:
   - Repo → **Releases** → **Draft a new release**.
   - **Tag**: `v1.0.0` (create it on publish). **Title**: `v1.0.0 — IEEE SusTech`.
   - Add a short note → **Publish release**.
4. Within a minute Zenodo ingests the release and mints a DOI. Find it under
   zenodo.org → **Upload** (or the GitHub settings page shows a DOI badge).
   You'll get two DOIs:
   - a **concept DOI** (always points to the latest version — cite this one), and
   - a **version DOI** (this exact v1.0.0 snapshot).

---

## Part 3 — Put the DOI back into the paper and repo

Once you have the DOI (e.g. `10.5281/zenodo.1234567`):

1. **Paper** — in `paper/greb_sustech2027.tex`, set the macro near the top:
   ```latex
   \newcommand{\artifacturl}{https://doi.org/10.5281/zenodo.1234567}
   ```
   Then rebuild: `cd paper && ./build_pdfa.sh`.
2. **CITATION.cff** — uncomment the `identifiers:` block and fill the DOI.
3. **README.md** — add the badge at the top:
   ```markdown
   [![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.1234567.svg)](https://doi.org/10.5281/zenodo.1234567)
   ```
4. Commit and (optionally) cut a `v1.0.1` release so the archived snapshot
   contains the DOI-stamped PDF.

---

## Notes
- **Public vs. private**: Zenodo only archives **public** repositories.
- **Author affiliation**: the paper and metadata list *Citibank*. If this work
  is not an official Citibank publication, consider adding a one-line disclaimer
  footnote (e.g., "The views expressed are the authors' own.") — ask if you'd
  like it added to the manuscript.
- **Datasets are not redistributed** here (they're CC-BY and pulled at runtime),
  so you are only licensing your own code (MIT) — clean and low-risk.
