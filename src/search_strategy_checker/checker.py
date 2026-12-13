"""PRESS-style checks for systematic review search strategies.

Dependency-free heuristics. This is an audit aid: it flags likely syntax,
translation and consistency problems for a human searcher / peer reviewer.
It does not run searches and does not replace PRESS peer review.
"""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from typing import Any

DATABASES = ("pubmed", "embase", "central", "cinahl", "wos", "clinicaltrials")
ALIASES = {
    "pubmed": "pubmed", "medline": "pubmed",
    "embase": "embase", "embase.com": "embase",
    "central": "central", "cochrane": "central", "cochrane central": "central",
    "cinahl": "cinahl", "ebsco": "cinahl", "ebscohost": "cinahl",
    "wos": "wos", "web of science": "wos", "webofscience": "wos",
    "clinicaltrials": "clinicaltrials", "clinicaltrials.gov": "clinicaltrials",
    "ctgov": "clinicaltrials", "registry": "clinicaltrials",
}
DISPLAY = {
    "pubmed": "PubMed", "embase": "Embase", "central": "CENTRAL",
    "cinahl": "CINAHL", "wos": "Web of Science",
    "clinicaltrials": "ClinicalTrials.gov",
}

# Recognised field tags / field codes per database (lower-cased).
FIELD_TAGS: dict[str, set[str]] = {
    "pubmed": {"tiab", "ti", "ab", "mesh terms", "mesh", "majr", "tw", "all fields",
               "pt", "publication type", "dp", "la", "language", "mh", "nm", "sh",
               "au", "ta", "jour", "pmid", "doi", "ot", "kw", "ad", "affiliation",
               "sb", "subset", "edat", "crdt", "mhda", "ppdat", "filter", "humans",
               "animals", "text word", "title/abstract", "title", "abstract"},
    "embase": {"ti", "ab", "kw", "ti,ab", "ti,ab,kw", "ab,ti", "exp", "de", "mj",
               "au", "jn", "py", "la", "lim", "hum", "humans", "animal", "animals",
               "randomized controlled trial", "controlled clinical trial"},
    "central": {"ti,ab,kw", "ti", "ab", "kw", "ti,ab", "mh", "mesh descriptor",
                "all text", "au", "so", "yr"},
    "cinahl": {"mh", "mm", "ti", "ab", "tx", "kw", "su", "au", "jn", "pt", "la",
               "dt", "mw", "word in subject heading", "exact subject heading"},
    "wos": {"ts", "ti", "ab", "ak", "au", "so", "py", "la", "dt", "kp", "de", "id",
            "all", "topic"},
    "clinicaltrials": {"area", "query.cond", "query.intr", "query.term",
                       "filter.advanced", "studytype", "allocation"},
}

HEADING_PATTERNS: dict[str, list[str]] = {
    "pubmed": [r"\[\s*(mesh terms|mesh|majr|mh)\s*\]"],
    "embase": [r"/exp\b", r"'[^']+'/(exp|de|mj)\b", r"\bexp\s+[^/]+/"],
    "central": [r"mesh descriptor", r"\bme?sh\b.*explode"],
    "cinahl": [r"\(\s*(MH|MM)\s+", r"\b(MH|MM)\s+\""],
    "wos": [],  # no controlled vocabulary
    "clinicaltrials": [r"AREA\[[^\]]+\]"],
}

TRIAL_TERMS = ("randomized", "randomised", "randomly", "randomized controlled trial",
               "randomised controlled trial", "controlled trial", "placebo",
               "clinical trial", "rct", "double-blind", "single-blind", "blinded")
DATE_PATTERNS = [r"\b(19|20)\d{2}\b\s*[-:/]\s*(19|20)\d{2}\b", r"\[dp\]", r"\bpy\s*=",
                 r"publication date", r"\bdt\s*=", r"AREA\[StartDate\]",
                 r"from\s+(19|20)\d{2}", r"\byr\s*="]
LANGUAGE_PATTERNS = [r"\[la\]", r"\benglish\b.*\b(language|lim|la)\b", r"language\s*[:=]",
                     r"\bla\s*=", r"/lim\b.*english", r"limit.*english"]


@dataclass
class Finding:
    database: str
    severity: str  # error | warning | info
    category: str  # PRESS-style category
    message: str
    line: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Report:
    title: str
    databases: list[str]
    findings: list[Finding] = field(default_factory=list)
    concept_matrix: dict[str, dict[str, bool]] = field(default_factory=dict)
    press: dict[str, str] = field(default_factory=dict)

    @property
    def errors(self) -> int:
        return sum(1 for f in self.findings if f.severity == "error")

    @property
    def warnings(self) -> int:
        return sum(1 for f in self.findings if f.severity == "warning")

    @property
    def passed(self) -> bool:
        return self.errors == 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "title": self.title,
            "databases": [DISPLAY.get(d, d) for d in self.databases],
            "passed": self.passed,
            "errors": self.errors,
            "warnings": self.warnings,
            "concept_matrix": self.concept_matrix,
            "press_checklist": self.press,
            "findings": [f.to_dict() for f in self.findings],
        }

    def to_markdown(self) -> str:
        status = "PASS" if self.passed else "CHECK"
        out = [f"# Search strategy check: {self.title}", "",
               f"**Result: {status}** — {self.errors} error(s), {self.warnings} warning(s), "
               f"{len(self.findings)} finding(s) across "
               f"{', '.join(DISPLAY.get(d, d) for d in self.databases) or 'no databases'}.",
               "",
               "> Audit aid only. It does not run searches and does not replace "
               "PRESS peer review by an information specialist.", ""]
        if self.concept_matrix:
            dbs = self.databases
            out += ["## Concept consistency", "",
                    "| Concept | " + " | ".join(DISPLAY.get(d, d) for d in dbs) + " |",
                    "|---|" + "---|" * len(dbs)]
            for concept, row in self.concept_matrix.items():
                cells = ["yes" if row.get(d) else "**missing**" for d in dbs]
                out.append(f"| {concept} | " + " | ".join(cells) + " |")
            out.append("")
        if self.press:
            out += ["## PRESS-style checklist", "", "| Area | Status |", "|---|---|"]
            for area, st in self.press.items():
                out.append(f"| {area} | {st} |")
            out.append("")
        out += ["## Findings", ""]
        if not self.findings:
            out.append("No findings.")
        else:
            out += ["| Database | Severity | Category | Line | Finding |",
                    "|---|---|---|---|---|"]
            for f in self.findings:
                msg = f.message.replace("|", "\\|")
                out.append(f"| {DISPLAY.get(f.database, f.database)} | {f.severity} | "
                           f"{f.category} | {f.line if f.line else ''} | {msg} |")
        out.append("")
        return "\n".join(out)


def normalize_db(name: str) -> str | None:
    return ALIASES.get(str(name).strip().lower())


def _lines(strategy: Any) -> list[str]:
    if isinstance(strategy, (list, tuple)):
        return [str(x) for x in strategy]
    return [ln for ln in str(strategy).splitlines() if ln.strip()] or [str(strategy)]


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def _term_present(term: str, text_norm: str) -> bool:
    t = _norm(term.rstrip("*$?"))
    if not t:
        return False
    # allow truncated stem matching: 'diabet' matches 'diabetes'
    return t in text_norm or any(w.startswith(t) for w in text_norm.split())


def check_strategies(data: dict[str, Any]) -> Report:
    title = str(data.get("title") or "Untitled review")
    raw = data.get("strategies") or {}
    concepts: dict[str, list[str]] = data.get("concepts") or {}
    strategies: dict[str, list[str]] = {}
    findings: list[Finding] = []

    for name, strat in raw.items():
        db = normalize_db(name)
        if db is None:
            findings.append(Finding(str(name), "warning", "translation",
                                    f"Unknown database '{name}'; generic checks only."))
            db = str(name).lower()
        strategies[db] = _lines(strat)

    report = Report(title=title, databases=list(strategies), findings=findings)
    if not strategies:
        findings.append(Finding("-", "error", "translation", "No strategies supplied."))
        report.press = _press(findings)
        return report

    date_limit: dict[str, bool] = {}
    lang_limit: dict[str, bool] = {}

    for db, lines in strategies.items():
        text = "\n".join(lines)
        low = text.lower()
        add = lambda sev, cat, msg, line=None: findings.append(  # noqa: E731
            Finding(db, sev, cat, msg, line))

        if not text.strip():
            add("error", "translation", "Strategy is empty.")
            continue

        # --- syntax: parentheses, brackets, quotes (per line and overall)
        for i, ln in enumerate(lines, 1):
            if ln.count("(") != ln.count(")"):
                add("error", "spelling/syntax",
                    f"Unbalanced parentheses ({ln.count('(')} open, {ln.count(')')} close).", i)
            if ln.count("[") != ln.count("]"):
                add("error", "spelling/syntax", "Unbalanced square brackets.", i)
            if ln.count('"') % 2:
                add("error", "spelling/syntax", "Odd number of double quotes.", i)
            if re.search(r"\(\s*\)", ln):
                add("warning", "spelling/syntax", "Empty parentheses ().", i)
            if re.search(r"\b(AND|OR|NOT)\s+(AND|OR|NOT)\b", ln):
                add("error", "boolean/proximity", "Two Boolean operators in a row.", i)
            if re.search(r"(^|\()\s*(AND|OR)\b", ln.strip()):
                add("error", "boolean/proximity", "Line starts with AND/OR.", i)
            if re.search(r"\b(AND|OR|NOT)\s*$", ln.strip()):
                add("error", "boolean/proximity", "Line ends with a Boolean operator.", i)
            # lowercase boolean operators can be searched as words in some interfaces
            if re.search(r"\b(and|or|not)\b", ln) and db in ("pubmed", "embase", "wos"):
                add("info", "boolean/proximity",
                    "Lowercase and/or/not found; use uppercase AND/OR/NOT so the "
                    "interface treats them as operators.", i)
            # truncation inside quotes usually disables it
            for q in re.findall(r'"([^"]*)"', ln):
                if any(c in q for c in "*$?"):
                    add("warning", "text word",
                        f"Truncation/wildcard inside quoted phrase \"{q}\"; most "
                        "interfaces ignore truncation inside quotes.", i)
            for stem in re.findall(r"\b([A-Za-z]{1,2})[*$]", ln):
                add("warning", "text word",
                    f"Very short truncation stem '{stem}*'; may retrieve many "
                    "irrelevant records or be rejected.", i)
            if db == "pubmed" and "$" in ln:
                add("warning", "text word",
                    "PubMed truncation is * not $; $ may be searched literally.", i)
            if db in ("embase", "cinahl") and re.search(r"\b\w+\?\w*\b", ln) is None and "?" in ln:
                add("info", "text word", "Check ? wildcard meaning in this interface.", i)

        # duplicate lines
        seen: dict[str, int] = {}
        for i, ln in enumerate(lines, 1):
            key = _norm(ln)
            if key and key in seen:
                add("warning", "translation", f"Duplicate of line {seen[key]}.", i)
            seen.setdefault(key, i)

        # --- field tags
        tags = _extract_tags(db, text)
        known = FIELD_TAGS.get(db, set())
        for tag in sorted(tags):
            if known and tag not in known:
                add("warning", "spelling/syntax",
                    f"Unrecognised field tag '{tag}' for {DISPLAY.get(db, db)}; "
                    "verify spelling/interface syntax.")
        if db in ("pubmed", "embase", "central", "cinahl", "wos") and not tags:
            add("warning", "text word",
                "No field tags found; free-text terms may search all fields "
                "(including affiliations/references) and reduce precision.")

        # --- subject headings
        pats = HEADING_PATTERNS.get(db, [])
        if pats and not any(re.search(p, text, re.I) for p in pats):
            add("warning", "subject headings",
                f"No controlled-vocabulary heading syntax found for "
                f"{DISPLAY.get(db, db)} (e.g. MeSH/Emtree/CINAHL heading); "
                "PRESS recommends headings plus free text.")
        if db == "wos":
            add("info", "subject headings",
                "Web of Science has no controlled vocabulary; ensure free-text "
                "synonyms cover heading concepts used elsewhere.")

        # --- trial hedge
        has_trial = any(t in low for t in TRIAL_TERMS)
        if not has_trial:
            if db == "central":
                add("info", "limits/filters",
                    "No trial hedge terms; acceptable if CENTRAL Trials collection "
                    "was selected, state this in methods.")
            elif db == "clinicaltrials":
                add("warning", "limits/filters",
                    "No randomised/interventional terms found; check "
                    "AREA[StudyType]INTERVENTIONAL and allocation handling.")
            else:
                add("warning", "limits/filters",
                    "No trial-hedge terms (randomized/randomised/trial/placebo) "
                    "found; if only RCTs are eligible, add a validated hedge.")
        if "randomized" in low and "randomised" not in low and db != "clinicaltrials":
            add("info", "text word",
                "Only 'randomized' spelling found; consider adding 'randomised'.")
        if "randomised" in low and "randomized" not in low and db != "clinicaltrials":
            add("info", "text word",
                "Only 'randomised' spelling found; consider adding 'randomized'.")

        # --- NOT caution
        if re.search(r"\bNOT\b", text):
            add("warning", "boolean/proximity",
                "NOT operator used; NOT can remove eligible records that mention "
                "the excluded concept. Justify or remove.")

        # --- proximity operators valid for database
        prox = re.findall(r"\b(NEAR|ADJ|NEXT|PRE|W|N)\s*/?\s*\d+\b", text, re.I)
        if prox and db == "pubmed":
            add("warning", "boolean/proximity",
                "Proximity operator found; PubMed supports only limited "
                "proximity syntax for title/abstract phrases, verify it runs.")

        # --- line-number references
        _check_line_refs(db, lines, add)

        # --- limits
        date_limit[db] = any(re.search(p, text, re.I) for p in DATE_PATTERNS)
        lang_limit[db] = any(re.search(p, text, re.I) for p in LANGUAGE_PATTERNS)

    # --- concept consistency
    if concepts:
        for concept, terms in concepts.items():
            row: dict[str, bool] = {}
            for db, lines in strategies.items():
                text_norm = _norm("\n".join(lines))
                row[db] = any(_term_present(t, text_norm) for t in terms)
                if not row[db]:
                    design = any(k in str(concept).lower()
                                 for k in ("design", "trial", "study type"))
                    if design and db == "central":
                        findings.append(Finding(
                            db, "info", "translation",
                            f"Concept '{concept}' not in CENTRAL strategy; "
                            "acceptable when the Trials collection is selected, "
                            "state this in methods."))
                    else:
                        findings.append(Finding(
                            db, "error", "translation",
                            f"Concept '{concept}' not found in {DISPLAY.get(db, db)} "
                            f"strategy (looked for: {', '.join(map(str, terms))})."))
            report.concept_matrix[str(concept)] = row
    else:
        findings.append(Finding(
            "-", "info", "translation",
            "No concepts supplied; add a concepts block to check that every "
            "database strategy covers the same population/intervention/design."))

    # --- limit consistency across databases
    for label, flags in (("date", date_limit), ("language", lang_limit)):
        if flags and any(flags.values()) and not all(flags.values()):
            with_lim = [DISPLAY.get(d, d) for d, v in flags.items() if v]
            without = [DISPLAY.get(d, d) for d, v in flags.items() if not v]
            findings.append(Finding(
                "-", "warning", "limits/filters",
                f"{label.capitalize()} limit appears in {', '.join(with_lim)} but "
                f"not in {', '.join(without)}; inconsistent limits can bias retrieval."))
        elif flags and all(flags.values()):
            findings.append(Finding(
                "-", "info", "limits/filters",
                f"{label.capitalize()} limit in every strategy; justify it in "
                "methods (PRESS: avoid unjustified limits)."))

    missing = [DISPLAY[d] for d in DATABASES if d not in strategies]
    if missing:
        findings.append(Finding(
            "-", "info", "translation",
            f"No strategy supplied for: {', '.join(missing)}. "
            "State databases searched in methods."))

    report.press = _press(findings)
    return report


def _extract_tags(db: str, text: str) -> set[str]:
    tags: set[str] = set()
    if db == "pubmed":
        tags |= {t.strip().lower() for t in re.findall(r"\[([^\]]+)\]", text)}
    elif db == "embase":
        tags |= {t.strip().lower() for t in re.findall(r"/([a-z,]+)\b", text.lower())}
        tags |= {t.strip().lower() for t in re.findall(r":([a-z,]+)\b", text.lower())}
    elif db == "central":
        tags |= {t.strip().lower() for t in re.findall(r":([a-z,]+)\b", text.lower())}
        if "mesh descriptor" in text.lower():
            tags.add("mesh descriptor")
    elif db == "cinahl":
        tags |= {t.strip().lower() for t in
                 re.findall(r"\(\s*([A-Z]{2})\s+", text)}
        tags |= {t.strip().lower() for t in
                 re.findall(r"\b([A-Z]{2})\s+\"", text)}
    elif db == "wos":
        tags |= {t.strip().lower() for t in
                 re.findall(r"\b([A-Z]{2})\s*=", text)}
    elif db == "clinicaltrials":
        if "area[" in text.lower():
            tags.add("area")
        tags |= {t.strip().lower() for t in
                 re.findall(r"(query\.\w+|filter\.advanced)", text.lower())}
    return {t for t in tags if t}


def _check_line_refs(db: str, lines: list[str], add) -> None:
    """Check #n / Sn references against defined line numbers."""
    defined: set[int] = set()
    for i, ln in enumerate(lines, 1):
        m = re.match(r"\s*(?:#|S)?(\d+)[\.\):]?\s+", ln)
        if m and (ln.strip().startswith(("#", "S")) or re.match(r"\s*\d+[\.\)]", ln)):
            defined.add(int(m.group(1)))
        else:
            defined.add(i)
    for i, ln in enumerate(lines, 1):
        # strip leading definition so '#1 diabetes' is not a self-reference
        body = re.sub(r"^\s*(?:#|S)?\d+[\.\):]?\s+", "", ln) \
            if re.match(r"\s*(?:#|S)\d+", ln) or re.match(r"\s*\d+[\.\)]", ln) else ln
        for ref in re.findall(r"(?:#|(?<![A-Za-z])S)(\d+)\b", body):
            n = int(ref)
            if n not in defined:
                add("error", "spelling/syntax",
                    f"Reference to undefined line {ref}.", i)
            elif n >= i and len(lines) > 1 and re.search(r"(?:#|S)\d+\s+(AND|OR)", body):
                add("warning", "spelling/syntax",
                    f"Line references itself or a later line ({ref}); "
                    "check line numbering.", i)


def _press(findings: list[Finding]) -> dict[str, str]:
    areas = ["translation", "boolean/proximity", "subject headings",
             "text word", "spelling/syntax", "limits/filters"]
    out: dict[str, str] = {}
    for area in areas:
        rel = [f for f in findings if f.category == area]
        if any(f.severity == "error" for f in rel):
            out[area] = "CHECK - errors found"
        elif any(f.severity == "warning" for f in rel):
            out[area] = "review warnings"
        else:
            out[area] = "no issues flagged"
    return out
