# Reproducing Figures, Screenshots, HTML & PDFs (`README_BUILD.md`)

All build scripts under `docs/study-guide/tools/` are deterministic, offline, and safe to run from the `ADTNM` repository (using `$env:PYTHONDONTWRITEBYTECODE = '1'` to prevent `__pycache__`).

## Dependencies
- **Java JDK `17+` / `24`** (`javac`, `java`) + deployed/compiled `..\the-one\target` classes (via `python install.py --one-dir ..\the-one`)
- **Python `3.10+`** packages: `markdown`, `pygments`, `matplotlib`, `numpy`, `scipy`, `pandas`, `reportlab`, `PyMuPDF` (`fitz`), `Pillow` (`PIL`)

> **Build Toolchain Note:** Pure-Python tooling renders the searchable offline HTML monograph (`markdown` + `pygments`) and bookmarked PDFs (`reportlab` + `PIL`), verified page-by-page using `fitz` (`PyMuPDF`) without external LaTeX or browser headless dependencies.

## Full Build Commands (PowerShell)
```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
python "docs\study-guide\tools\extract_code_inventory.py"
python "docs\study-guide\tools\generate_figures.py"
python "docs\study-guide\tools\capture_screenshots.py"
python "docs\study-guide\tools\build_study_guide.py"
python "docs\study-guide\tools\run_quality_gates.py"
```

## Deliverables (`docs/study-guide/build/`)
- `ADTNM_Study_Guide.html` — Single-file offline reader with collapsible sidebar, embedded SVG/PNG figures, and instant full-text search.
- `ADTNM_Study_Guide.pdf` — Bookmarked multi-chapter monograph PDF with clickable navigation outlines and 300-DPI figures.
- `ADTNM_Executive_Summary.pdf` — Standalone `<= 2`-page brief covering `suite24h` (`1,862` runs, `202` tests).
- `ADTNM_One_Page_Cheatsheet.pdf` — Standalone strictly `1`-page quick-reference card.
