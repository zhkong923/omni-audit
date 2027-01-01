# Building the report

Use a full TeX Live installation with pdfLaTeX, BibTeX, geometry, Times, natbib, cuted, caption and PGFPlots 1.18. From the project root run `python -B scripts/build_paper.py`. It runs pdfLaTeX, BibTeX and two pdfLaTeX passes on main, followed by three pdfLaTeX passes on supplementary. Outputs are main.pdf and supplementary.pdf in this directory. No shell escape or media extraction is required.

The public article uses standard LaTeX classes. The delivery plot and exchange schematic replace case imagery. The two signal rasters visualize synthesized tones. Data tables and figure styles are local. See [reproduction levels](../docs/reproduction.md).
