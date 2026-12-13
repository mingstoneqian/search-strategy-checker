# Quick start
```bash
pip install search-strategy-checker
search-check check examples/strategies.json
search-check check examples/strategies.json --format json -o report.json
```
Input JSON: `title`, `concepts` (concept -> synonym terms), `strategies`
(database -> string or list of lines). Directory mode: one `<database>.txt`
per database plus optional `concepts.json`.
Exit code 1 on errors unless `--no-fail`.
