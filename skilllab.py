#!/usr/bin/env python3
"""Agent Skill Lab: zero-dependency Agent Skills inspector and paired-evaluation reporter.

    python3 skilllab.py inspect ./my-skill [--json] [--strict]
    python3 skilllab.py compare baseline.json with-skill.json [--json]

Inspected content is treated as untrusted data: it is read, never executed.
Symlinks are not followed and nothing outside the skill directory is read.
"""
import argparse
import json
import math
import os
import re
import sys

VERSION = "0.1.0"
HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "rules.json"), encoding="utf-8") as _f:
    RULES = json.load(_f)
SPEC, LIM, TH, CHECKS = RULES["spec"], RULES["limits"], RULES["thresholds"], RULES["checks"]
PATTERNS = [(p["id"], re.compile(p["regex"], re.I if "i" in p.get("flags", "") else 0)) for p in RULES["patterns"]]
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
WS = r"[ \t\r\n\f\v]"
WORD_RE = re.compile(r"[^ \t\r\n\f\v]+")
KEY_RE = re.compile(r"^([A-Za-z0-9_-]+):(.*)$")
SUB_RE = re.compile(r"^[ \t]+([A-Za-z0-9_.-]+):(.*)$")
LINK_RE = re.compile(r"\]\(([^)\s]+)\)")
TICK_RE = re.compile(r"`((?:scripts|references|assets)/[A-Za-z0-9_./-]+)`")
SCHEME_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")
TEXT_EXT = {".md", ".txt", ".sh", ".bash", ".zsh", ".py", ".js", ".mjs", ".ts", ".json", ".yaml", ".yml", ".toml", ".rb", ".ps1", ".bat", ""}
SKIP_DIRS = {".git", "node_modules", "__pycache__"}


def fmt(template, args):
    return re.sub(r"\{(\d)\}", lambda m: str(args[int(m.group(1))]), template)


def normalize(text):
    if text.startswith("﻿"):
        text = text[1:]
    return text.replace("\r\n", "\n").replace("\r", "\n")


def measure(text):
    lines = 0 if text == "" else text.count("\n") + (0 if text.endswith("\n") else 1)
    return {"bytes": len(text.encode("utf-8")), "chars": len(text), "words": len(WORD_RE.findall(text)), "lines": lines}


def est_tokens(chars):
    return int(math.ceil(chars / TH["chars_per_token"]))


def unquote(s):
    s = s.strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in "'\"":
        return s[1:-1]
    return s


def split_frontmatter(text):
    lines = text.split("\n")
    if lines[0].rstrip() != "---":
        return {"state": "none", "fm": [], "body": text, "offset": 0}
    for i in range(1, len(lines)):
        if lines[i].rstrip() == "---":
            return {"state": "ok", "fm": lines[1:i], "body": "\n".join(lines[i + 1:]), "offset": i + 1}
    return {"state": "unterminated", "fm": [], "body": text, "offset": 0}


def parse_fields(fm):
    """Small YAML subset: scalars, folded/literal blocks, one-level maps, '- ' lists."""
    fields, issues, i, n = {}, [], 0, len(fm)
    while i < n:
        raw, ln = fm[i], i + 2
        i += 1
        if raw.strip() == "" or raw.lstrip().startswith("#"):
            continue
        m = KEY_RE.match(raw)
        if not m:
            issues.append(("H009", raw.strip()[:60], ln))
            continue
        key, rest = m.group(1), m.group(2).strip()
        block = []
        while i < n and (fm[i].strip() == "" or fm[i][0] in " \t"):
            block.append(fm[i])
            i += 1
        while block and block[-1].strip() == "":
            block.pop()
        block = [b for b in block if b.strip() != ""]
        if key in fields:
            issues.append(("H010", key, ln))
        if re.match(r"^[|>][+-]?$", rest):
            sep = "\n" if rest[0] == "|" else " "
            val = sep.join(b.strip() for b in block)
        elif rest == "":
            if not block:
                val = ""
            elif all(b.strip().startswith("- ") for b in block):
                val = [b.strip()[2:].strip() for b in block]
            elif all(SUB_RE.match(b) for b in block):
                val = {}
                for b in block:
                    sm = SUB_RE.match(b)
                    val[sm.group(1)] = unquote(sm.group(2))
            else:
                val = " ".join(b.strip() for b in block)
        else:
            val = unquote(" ".join([rest] + [b.strip() for b in block]))
        fields[key] = val
    return fields, issues


def norm_line(line):
    s = re.sub(r"^[ \t\r\n\f\v>*+\-#]+", "", line.lower())
    return re.sub(WS + "+", " ", s).strip()


def name_problem(name):
    if len(name) > SPEC["name_max"]:
        return "longer than 64 characters"
    if not re.match(r"^[a-z0-9-]+$", name):
        return "only lowercase ASCII letters, digits and hyphens are allowed"
    if name.startswith("-") or name.endswith("-"):
        return "must not start or end with a hyphen"
    if "--" in name:
        return "must not contain consecutive hyphens"
    return None


def make(fid, args=(), line=None, file="SKILL.md", excerpt=None):
    c = CHECKS[fid]
    f = {"id": fid, "level": c["level"], "message": fmt(c["message"], args), "file": file, "line": line}
    if "severity" in c:
        f["severity"] = c["severity"]
    if excerpt is not None:
        f["excerpt"] = excerpt
    return f


def scan_security(text, file):
    out = []
    for ln, line in enumerate(text.split("\n"), 1):
        for pid, rx in PATTERNS:
            if rx.search(line):
                out.append(make(pid, line=ln, file=file, excerpt=line.strip()[:100]))
        if len(out) >= TH["max_findings_per_file"]:
            break
    return out[: TH["max_findings_per_file"]]


def analyze(text, dir_name=None):
    """Analyze SKILL.md text. Pure function shared (by rules.json) with docs/app.js."""
    text = normalize(text)
    res = {"findings": [], "fields": {}, "refs": [], "measurements": None}
    F = res["findings"]
    size = len(text.encode("utf-8"))
    if size > LIM["max_skill_md_bytes"]:
        F.append(make("S012", (size, LIM["max_skill_md_bytes"])))
        return res
    fm = split_frontmatter(text)
    body, offset = fm["body"], fm["offset"]
    fields, issues = parse_fields(fm["fm"])
    res["fields"] = fields
    m_all, m_body = measure(text), measure(body)
    res["measurements"] = {
        "skill_md": m_all,
        "body": m_body,
        "estimated_tokens": {
            "value": est_tokens(m_all["chars"]),
            "method": "ceil(characters / %d). A rough heuristic, not a tokenizer; real counts vary by model." % TH["chars_per_token"],
        },
    }
    if fm["state"] == "none":
        F.append(make("S002", line=1))
    elif fm["state"] == "unterminated":
        F.append(make("S003", line=1))
    else:
        for fid, detail, ln in issues:
            F.append(make(fid, (detail, ln), line=ln))
        for k in fields:
            if k not in SPEC["allowed_fields"]:
                F.append(make("H001", (k,)))
        for k in SPEC["string_fields"]:
            if k in fields and not isinstance(fields[k], str):
                F.append(make("S011", (k,)))
        name, desc = fields.get("name"), fields.get("description")
        if name is None or (isinstance(name, str) and name.strip() == ""):
            F.append(make("S004"))
        elif isinstance(name, str):
            prob = name_problem(name)
            if prob:
                F.append(make("S005", (name, prob)))
            elif dir_name is not None and name != dir_name:
                F.append(make("S006", (name, dir_name)))
        if desc is None or (isinstance(desc, str) and desc.strip() == ""):
            F.append(make("S007"))
        elif isinstance(desc, str):
            if len(desc) > SPEC["description_max"]:
                F.append(make("S008", (len(desc),)))
            elif len(desc) < TH["description_min_chars"]:
                F.append(make("H005", (len(desc),)))
        comp = fields.get("compatibility")
        if isinstance(comp, str) and len(comp) > SPEC["compatibility_max"]:
            F.append(make("S009", (len(comp),)))
        if "metadata" in fields and not isinstance(fields["metadata"], dict):
            F.append(make("S010"))
    if body.strip() == "":
        F.append(make("H012"))
    if m_body["lines"] > TH["body_lines_warn"]:
        F.append(make("H002", (m_body["lines"],)))
    if res["measurements"]["estimated_tokens"]["value"] > TH["est_tokens_warn"]:
        F.append(make("H003", (res["measurements"]["estimated_tokens"]["value"],)))
    # repeated instruction lines
    seen, order = {}, []
    for i, line in enumerate(body.split("\n")):
        if line.strip().startswith("```"):
            continue
        key = norm_line(line)
        if len(key) < TH["dup_min_chars"]:
            continue
        if key not in seen:
            seen[key] = []
            order.append(key)
        seen[key].append(offset + i + 1)
    dups = 0
    for key in order:
        if len(seen[key]) >= 2 and dups < TH["dup_max_findings"]:
            dups += 1
            F.append(make("H004", (len(seen[key]), ", ".join(str(x) for x in seen[key][:8]), key[:60]), line=seen[key][0]))
    # references
    refs = []
    for rx in (LINK_RE, TICK_RE):
        for m in rx.finditer(body):
            r = m.group(1)
            if SCHEME_RE.match(r) or r.startswith("#"):
                continue
            r = r.split("#")[0]
            if r and r not in refs:
                refs.append(r)
    res["refs"] = refs
    for r in refs:
        if r.startswith("/") or ".." in r.split("/"):
            F.append(make("H007", (r,)))
    F.extend(scan_security(text, "SKILL.md"))
    return res


# ---------- directory inspection (CLI only) ----------

def read_regular(path, limit):
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(path, flags)
    with os.fdopen(fd, "rb") as fh:
        return fh.read(limit + 1)


def collect(root):
    files, notes, stack = [], [], [(root, 0)]
    while stack:
        d, depth = stack.pop()
        with os.scandir(d) as it:
            entries = sorted(it, key=lambda e: e.name)
        for e in entries:
            rel = os.path.relpath(e.path, root)
            if e.is_symlink():
                notes.append(make("H011", (rel,), file=rel))
            elif e.is_dir(follow_symlinks=False):
                if e.name in SKIP_DIRS:
                    continue
                if depth + 1 > LIM["max_depth"]:
                    notes.append(make("H013", ("max depth %d" % LIM["max_depth"],)))
                else:
                    stack.append((e.path, depth + 1))
            elif e.is_file(follow_symlinks=False):
                if len(files) >= LIM["max_files"]:
                    notes.append(make("H013", ("max %d files" % LIM["max_files"],)))
                    return files, notes
                files.append({"path": rel, "bytes": e.stat(follow_symlinks=False).st_size})
    return files, notes


def inspect_dir(path):
    if os.path.islink(path):
        raise SystemExit("error: refusing to inspect a symbolic link: %s" % path)
    if not os.path.isdir(path):
        raise SystemExit("error: not a directory: %s" % path)
    root = os.path.realpath(path)
    dir_name = os.path.basename(root)
    files, notes = collect(root)
    files.sort(key=lambda f: f["path"])
    findings = list(notes)
    skill_path = os.path.join(root, "SKILL.md")
    result = {"findings": [], "fields": {}, "refs": [], "measurements": None}
    if os.path.islink(skill_path):
        findings.append(make("S013"))
    elif not os.path.isfile(skill_path):
        findings.append(make("S001"))
    else:
        raw = read_regular(skill_path, LIM["max_skill_md_bytes"])
        if len(raw) > LIM["max_skill_md_bytes"]:
            findings.append(make("S012", (os.path.getsize(skill_path), LIM["max_skill_md_bytes"])))
        else:
            result = analyze(raw.decode("utf-8", errors="replace"), dir_name)
            findings = result["findings"] + findings
            for r in result["refs"]:
                if r.startswith("/") or ".." in r.split("/"):
                    continue
                cand = os.path.join(root, r)
                real = os.path.realpath(cand)
                if real != root and not real.startswith(root + os.sep):
                    findings.append(make("H007", (r,)))
                elif not os.path.lexists(cand):
                    findings.append(make("H006", (r,)))
    budget = LIM["max_total_read_bytes"]
    for f in files:
        if f["bytes"] >= TH["large_file_bytes"]:
            findings.append(make("H008", (f["path"], f["bytes"]), file=f["path"]))
        if f["path"] == "SKILL.md" or os.path.splitext(f["path"])[1].lower() not in TEXT_EXT:
            continue
        if f["bytes"] > LIM["max_skill_md_bytes"] or f["bytes"] > budget:
            continue
        try:
            data = read_regular(os.path.join(root, f["path"]), f["bytes"])
        except OSError:
            continue
        budget -= len(data)
        if b"\x00" in data:
            continue
        findings.extend(scan_security(normalize(data.decode("utf-8", errors="replace")), f["path"]))
    return build_report(path, result, findings, files)


def build_report(path, result, findings, files):
    spec = [f for f in findings if f["level"] == "spec"]
    heur = [f for f in findings if f["level"] == "heuristic"]
    sec = [f for f in findings if f["level"] == "security"]
    seen, suggestions = set(), []
    for f in findings:
        s = CHECKS[f["id"]]["suggestion"]
        if s not in seen:
            seen.add(s)
            suggestions.append(s)
    return {
        "tool": "skilllab", "version": VERSION, "specification": SPEC["url"], "path": path,
        "notice": "Static analysis only. Findings are advisory heuristics, not a security audit, and say nothing about measured agent performance. Token figures are estimates.",
        "measurements": result["measurements"],
        "frontmatter": result["fields"],
        "references": result["refs"],
        "files": files,
        "summary": {"spec_violations": len(spec), "heuristic_warnings": len(heur), "security_advisories": len(sec)},
        "findings": findings,
        "suggestions": suggestions,
    }


def render_report(r):
    out = ["Agent Skill Lab %s - inspecting %s" % (r["version"], r["path"]), "Spec: " + r["specification"], ""]
    m = r["measurements"]
    if m:
        out.append("MEASUREMENTS (SKILL.md, exact)")
        for label, key in (("whole file", "skill_md"), ("body only", "body")):
            x = m[key]
            out.append("  %-10s %6d bytes  %6d chars  %5d words  %4d lines" % (label, x["bytes"], x["chars"], x["words"], x["lines"]))
        out.append("  ESTIMATED tokens: ~%d  (%s)" % (m["estimated_tokens"]["value"], m["estimated_tokens"]["method"]))
        out.append("  files in directory: %d, total %d bytes" % (len(r["files"]), sum(f["bytes"] for f in r["files"])))
        out.append("")
    titles = (("spec", "SPECIFICATION VIOLATIONS"), ("heuristic", "HEURISTIC WARNINGS (not spec rules)"), ("security", "SECURITY ADVISORIES (heuristic, not an audit)"))
    for level, title in titles:
        items = [f for f in r["findings"] if f["level"] == level]
        out.append("%s: %d" % (title, len(items)))
        for f in items:
            loc = f["file"] + (":%d" % f["line"] if f["line"] else "")
            sev = "[%s] " % f["severity"] if f.get("severity") else ""
            out.append("  - %s %s%s (%s)" % (f["id"], sev, f["message"], loc))
            if f.get("excerpt"):
                out.append("      > " + f["excerpt"])
        out.append("")
    if r["suggestions"]:
        out.append("SUGGESTIONS")
        out.extend("  * " + s for s in r["suggestions"])
        out.append("")
    out.append(r["notice"])
    return "\n".join(out)


# ---------- paired comparison ----------

def is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def load_run(path):
    with open(path, "rb") as fh:
        data = fh.read(1048577)
    if len(data) > 1048576:
        raise SystemExit("error: %s is larger than 1 MiB" % path)
    try:
        obj = json.loads(data.decode("utf-8"))
    except ValueError as e:
        raise SystemExit("error: %s is not valid JSON: %s" % (path, e))
    if not isinstance(obj, dict):
        raise SystemExit("error: %s must contain a JSON object" % path)
    return obj


def metric(run, name):
    if name == "tokens_total":
        t = run.get("tokens")
        if not isinstance(t, dict):
            return None
        if is_num(t.get("total")):
            return t["total"]
        if is_num(t.get("input")) and is_num(t.get("output")):
            return t["input"] + t["output"]
        return None
    if name == "error_count":
        e = run.get("errors")
        return len(e) if isinstance(e, list) else None
    v = run.get(name)
    if name == "passed":
        return v if isinstance(v, bool) else None
    return v if is_num(v) else None


def compare_runs(base, ws):
    warnings = []
    if base.get("with_skill") is not False:
        warnings.append("baseline run is not marked with_skill=false")
    if ws.get("with_skill") is not True:
        warnings.append("with-skill run is not marked with_skill=true")
    for k in ("agent", "model", "cli_version", "task_id"):
        a, b = base.get(k), ws.get(k)
        if a is None or b is None:
            warnings.append("%s is unknown for at least one run; comparability cannot be confirmed" % k)
        elif a != b:
            warnings.append("%s differs between runs (%r vs %r); the comparison is not controlled" % (k, a, b))
    rows = []
    for name in ("passed", "tests_passed", "duration_seconds", "tokens_total", "tool_calls", "error_count"):
        a, b = metric(base, name), metric(ws, name)
        row = {"metric": name, "baseline": a, "with_skill": b, "delta": None, "delta_percent": None}
        if is_num(a) and is_num(b):
            row["delta"] = round(b - a, 4)
            row["delta_percent"] = round((b - a) / a * 100, 2) if a != 0 else None
        rows.append(row)
    synthetic = bool(base.get("synthetic")) or bool(ws.get("synthetic"))
    pa, pb = metric(base, "passed"), metric(ws, "passed")
    if pa is None or pb is None:
        outcome = "unknown (pass/fail missing in at least one run)"
    elif pa == pb:
        outcome = "same result in both runs (%s)" % ("pass" if pa else "fail")
    else:
        outcome = "result changed: baseline %s, with-skill %s" % ("pass" if pa else "fail", "pass" if pb else "fail")
    return {
        "tool": "skilllab", "version": VERSION,
        "evidence_level": "synthetic-fixture" if synthetic else "single-pair-preliminary",
        "runs": {"baseline": {k: base.get(k) for k in ("label", "agent", "model", "cli_version", "skill_version", "task_id")},
                 "with_skill": {k: ws.get(k) for k in ("label", "agent", "model", "cli_version", "skill_version", "task_id")}},
        "outcome": outcome, "metrics": rows, "warnings": warnings,
        "errors": {"baseline": base.get("errors"), "with_skill": ws.get("errors")},
        "notice": "Unknown metrics stay null and are never estimated. One paired run is preliminary evidence, not proof of general performance. No subscription-limit usage is inferred.",
    }


def render_compare(c):
    out = []
    if c["evidence_level"] == "synthetic-fixture":
        out += ["*** SYNTHETIC FIXTURE DATA - NOT REAL AI BENCHMARK EVIDENCE ***", ""]
    out.append("Agent Skill Lab paired comparison (evidence level: %s)" % c["evidence_level"])
    for k in ("baseline", "with_skill"):
        r = c["runs"][k]
        out.append("  %-10s agent=%s model=%s cli=%s skill=%s task=%s" % (k, r["agent"], r["model"], r["cli_version"], r["skill_version"], r["task_id"]))
    out += ["", "Outcome: " + c["outcome"], "", "%-18s %14s %14s %12s %10s" % ("metric", "baseline", "with-skill", "delta", "delta %")]
    show = lambda v: "null" if v is None else str(v)
    for r in c["metrics"]:
        out.append("%-18s %14s %14s %12s %10s" % (r["metric"], show(r["baseline"]), show(r["with_skill"]), show(r["delta"]), show(r["delta_percent"])))
    if c["warnings"]:
        out += ["", "Comparability warnings:"] + ["  - " + w for w in c["warnings"]]
    out += ["", c["notice"]]
    return "\n".join(out)


def main(argv=None):
    p = argparse.ArgumentParser(prog="skilllab", description=__doc__.split("\n")[0])
    p.add_argument("--version", action="version", version="skilllab " + VERSION)
    sub = p.add_subparsers(dest="cmd", required=True)
    pi = sub.add_parser("inspect", help="statically inspect a skill directory")
    pi.add_argument("path")
    pi.add_argument("--json", action="store_true", help="print the JSON report")
    pi.add_argument("--strict", action="store_true", help="exit 1 on any finding, not only spec violations")
    pc = sub.add_parser("compare", help="compare baseline and with-skill run results")
    pc.add_argument("baseline")
    pc.add_argument("with_skill")
    pc.add_argument("--json", action="store_true")
    a = p.parse_args(argv)
    if a.cmd == "inspect":
        rep = inspect_dir(a.path)
        print(json.dumps(rep, indent=2, ensure_ascii=False) if a.json else render_report(rep))
        s = rep["summary"]
        bad = s["spec_violations"] + (s["heuristic_warnings"] + s["security_advisories"] if a.strict else 0)
        return 1 if bad else 0
    rep = compare_runs(load_run(a.baseline), load_run(a.with_skill))
    print(json.dumps(rep, indent=2, ensure_ascii=False) if a.json else render_compare(rep))
    return 0


if __name__ == "__main__":
    sys.exit(main())
