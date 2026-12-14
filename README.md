# Search Strategy Checker

[![CI](https://github.com/mingstoneqian/search-strategy-checker/actions/workflows/ci.yml/badge.svg)](https://github.com/mingstoneqian/search-strategy-checker/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/search-strategy-checker.svg)](https://pypi.org/project/search-strategy-checker/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25169205.svg)](https://doi.org/10.5281/zenodo.25169205)

A small, dependency-free Python CLI that audits systematic review **search
strategies** before you run or submit them. It checks the same strategy
translated across **PubMed, Embase, CENTRAL, CINAHL, Web of Science and
ClinicalTrials.gov** and writes a PRESS-style report (Markdown or JSON).

> Audit aid only. It does not run searches and does not replace PRESS peer
> review by an information specialist / librarian.

## What it checks

- **Concept consistency** — every concept (population, intervention, design…)
  present in every database strategy, with a consistency matrix
- **Boolean / syntax** — unbalanced parentheses, brackets and quotes, doubled
  or dangling AND/OR/NOT, lowercase operators, NOT-operator caution,
  proximity-operator validity
- **Field tags** — unrecognised tags per interface (`[tiab]`, `:ti,ab,kw`,
  `MH`, `TS=`, `AREA[...]`…), missing field tags
- **Subject headings** — MeSH / Emtree `/exp` / CENTRAL MeSH descriptor /
  CINAHL `MH` present where expected; Web of Science free-text note
- **Trial hedge** — randomized/randomised/trial/placebo terms, spelling
  variants, CENTRAL Trials-collection and ClinicalTrials.gov allocation notes
- **Limits** — date and language limits detected and compared across
  databases (inconsistent limits flagged)
- **Truncation / wildcards** — truncation inside quotes, very short stems,
  `$` vs `*` in PubMed
- **Line references** — `#1 AND #2`, CINAHL `S1 AND S2` checked against
  defined lines
- **PRESS-style checklist** — translation, Boolean/proximity, subject
  headings, text word, spelling/syntax, limits/filters

## Install

```bash
pip install search-strategy-checker
```

## Quick start

```bash
search-check check examples/strategies.json
search-check check examples/strategies.json --format json -o report.json
search-check check my-strategies/          # directory of pubmed.txt, embase.txt, ...
```

Exit code is `1` when errors are found (use `--no-fail` to override), so it
fits pre-submission checklists and CI.

Input is JSON with `concepts` and per-database `strategies` (string or list
of lines). See [examples/strategies.json](examples/strategies.json) — a
synthetic example. In directory mode, add an optional `concepts.json`.

Docs: https://mingstoneqian.github.io/search-strategy-checker/

Companion tool: [meta-analysis-audit-toolkit](https://github.com/mingstoneqian/meta-analysis-audit-toolkit)
checks PRISMA counts, effect sizes, heterogeneity and RoB/GRADE tables.

## Citation

See [CITATION.cff](CITATION.cff). MIT licensed.
