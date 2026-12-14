"""zk-stack-catalog tool.

  python3 scripts/catalog.py validate          offline: schema, provenance, vocabulary, gas cells, wording
  python3 scripts/catalog.py render            offline: writes CATALOG.md and the table in README.md
  python3 scripts/catalog.py render --check    offline: fails if CATALOG.md or README.md differ from the data
  python3 scripts/catalog.py stats             offline: counts, including how each READ fact is checked
  python3 scripts/catalog.py verify-sources    network: re-reads every quote, repository commit and release
  python3 scripts/catalog.py verify-gas <dir>  offline: re-derives the gas extract from an eth-verifier-costs checkout
  python3 scripts/catalog.py linkcheck         network: requests every URL in the data

A local wording denylist (one regular expression per line, # for comments) is applied by validate when
CATALOG_DENYLIST names a file or .local/denylist.txt exists; neither is part of the repository.

Exit status is 0 only when every check passes.
"""
import argparse
import datetime
import glob
import json
import os
import re
import sys
import urllib.error
import urllib.request

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))

ROW_DIR = os.path.join(ROOT, "data", "rows")
SCHEMA = os.path.join(ROOT, "schema", "row.schema.json")
VOCAB = os.path.join(ROOT, "schema", "vocabulary.json")
GAS = os.path.join(ROOT, "data", "gas", "eth-verifier-costs.json")
GAS_SOURCE = "eth-verifier-costs:rows/table.json"
EVC_URL = "https://github.com/hisoka-io/eth-verifier-costs"
UNATTACHED = os.path.join(ROOT, "data", "gas", "unattached.json")
GAS_ROW_ONLY = {"project", "transactions", "upstreamSource", "ownWork"}
OWN_WORK = os.path.join(ROOT, "data", "gas", "own-work.json")
EXPECTED_ROWS = 20

# Wording gate over the catalog's own text (quotes from upstream files are exempt; they are citations).
BANNED = [
    (r"\bKEPT\b|\bSET ASIDE\b|\bWATCH\b|\bOPEN\b", "verdict word"),
    (r"(?i)quantum[- ]resi[s]tant|quantum[- ]sa[f]e|\bpq[- ]sa[f]e\b|curve[-]free", "banned phrase"),
    (r"(?i)\b(post[- ]quantum|pq|quantum)[- ]secure\b", "banned phrase"),
    (r"(?i)\b\d+[- ]bits? (of )?security\b|\bsecurity level\b|\bbits of security\b", "security-level claim"),
    (r"(?i)\brecommend|\bbest\b|\bfastest\b|\bleading\b|\bsuperior\b|\bshould use\b"
     r"|\btop[- ](choice|pick|tier|ranked|performer)\b"
     r"|\bmost (efficient|secure|performant|advanced|popular|mature|widely)\b", "ranking or recommendation"),
    (r"(?i)\bfirst\b", "priority claim ('first')"),
    ("[\u2013\u2014]", "en or em dash"),
]
LOCAL_DENYLIST = os.path.join(ROOT, ".local", "denylist.txt")
# Evidence a licence quote must carry for each SPDX id in a licence value.
LICENCE_EVIDENCE = {
    "MIT": [r"\bMIT\b|Permission is hereby granted"],
    "Apache-2.0": [r"(?i)\bapache\b"],
    "GPL-3.0": [r"GNU GENERAL PUBLIC LICENSE", r"Version 3\b"],
}
# How a READ fact without quotes is re-checked by a script.
CHECKED_WITHOUT_QUOTES = {"latestRelease": "release API", "repository": "repository commit read", "gas": "gas cell"}
FIRST_DATE = datetime.date(2020, 1, 1)
QUOTE_KEYS = {"quotes"}


# ---------------------------------------------------------------- small JSON Schema interpreter
class SchemaError(Exception):
    pass


def _type_ok(v, t):
    return {"object": isinstance(v, dict), "array": isinstance(v, list), "string": isinstance(v, str),
            "integer": isinstance(v, int) and not isinstance(v, bool), "null": v is None,
            "boolean": isinstance(v, bool),
            "number": isinstance(v, (int, float)) and not isinstance(v, bool)}[t]


def check(v, s, root, path, errs):
    if "$ref" in s:
        ref = s["$ref"]
        if not ref.startswith("#/$defs/"):
            raise SchemaError(f"unsupported $ref {ref}")
        check(v, root["$defs"][ref[len("#/$defs/"):]], root, path, errs)
    if "type" in s:
        types = s["type"] if isinstance(s["type"], list) else [s["type"]]
        if not any(_type_ok(v, t) for t in types):
            errs.append(f"{path}: expected {s['type']}, got {type(v).__name__}")
            return
    if "enum" in s and v not in s["enum"]:
        errs.append(f"{path}: {v!r} not in {s['enum']}")
    if isinstance(v, str):
        if "pattern" in s and not re.search(s["pattern"], v):
            errs.append(f"{path}: {v!r} does not match {s['pattern']}")
        if "minLength" in s and len(v) < s["minLength"]:
            errs.append(f"{path}: shorter than {s['minLength']}")
    if isinstance(v, dict):
        for k in s.get("required", []):
            if k not in v:
                errs.append(f"{path}: missing {k}")
        props = s.get("properties", {})
        for k, sub in props.items():
            if k in v:
                check(v[k], sub, root, f"{path}.{k}", errs)
        if s.get("additionalProperties") is False:
            allowed = set(props)
            if "$ref" in s:
                allowed |= set(root["$defs"][s["$ref"][len("#/$defs/"):]].get("properties", {}))
            for k in v:
                if k not in allowed:
                    errs.append(f"{path}: unexpected key {k}")
    if isinstance(v, list) and "items" in s:
        for i, x in enumerate(v):
            check(x, s["items"], root, f"{path}[{i}]", errs)
    for key in ("oneOf", "anyOf"):
        if key in s:
            hits = 0
            for alt in s[key]:
                e = []
                check(v, alt, root, path, e)
                hits += not e
            if (key == "oneOf" and hits != 1) or (key == "anyOf" and hits == 0):
                errs.append(f"{path}: {key} matched {hits} alternatives")


# ---------------------------------------------------------------- loading
def load_json(p):
    with open(p) as f:
        return json.load(f)


def load_rows():
    rows = []
    for p in sorted(glob.glob(os.path.join(ROW_DIR, "*.json"))):
        rows.append((p, load_json(p)))
    return rows


def own_strings(node, path=""):
    """Every string in a row except upstream quotes."""
    if isinstance(node, dict):
        for k, v in node.items():
            if k in QUOTE_KEYS:
                continue
            yield from own_strings(v, f"{path}.{k}")
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from own_strings(v, f"{path}[{i}]")
    elif isinstance(node, str):
        yield path, node


def github_repo(url):
    m = re.match(r"https://github\.com/([^/]+/[^/#?]+)", url)
    return m.group(1) if m else None


# ---------------------------------------------------------------- validate
def norm(s):
    return re.sub(r"\s+", " ", s).strip()


def load_denylist():
    p = os.environ.get("CATALOG_DENYLIST") or (LOCAL_DENYLIST if os.path.exists(LOCAL_DENYLIST) else None)
    if not p:
        return None, []
    pats = []
    with open(p) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#"):
                pats.append(line)
    return p, pats


def parse_date(s):
    try:
        return datetime.date.fromisoformat(s)
    except ValueError:
        return None


def licence_errors(value, quotes):
    text = " ".join(norm(q["text"]) for q in quotes)
    errs = []
    for lid in re.split(r"\s+(?:OR|AND)\s+", value.strip("() ")):
        rules = LICENCE_EVIDENCE.get(lid)
        if rules is None:
            errs.append(f"licence id {lid!r} has no evidence rule")
        elif not all(re.search(rx, text) for rx in rules):
            errs.append(f"licence id {lid!r} not supported by the quotes")
    return errs


def check_method(fname, prov):
    if prov["tag"] != "READ":
        return None
    if prov.get("quotes"):
        return "quote"
    return CHECKED_WITHOUT_QUOTES.get(fname)


def validate(args):
    schema, vocab, gas = load_json(SCHEMA), load_json(VOCAB)["tags"], load_json(GAS)
    rows = load_rows()
    errs = []
    ids = set()
    today = datetime.datetime.now(datetime.timezone.utc).date()
    deny_path, deny = load_denylist()
    attached = {}
    for p, row in rows:
        name = os.path.basename(p)
        e = []
        check(row, schema, schema, row.get("id", name), e)
        errs += [f"{name}: {x}" for x in e]
        if e:
            continue
        rid = row["id"]
        if name != rid + ".json":
            errs.append(f"{name}: id {rid} does not match the file name")
        if rid in ids:
            errs.append(f"{name}: duplicate id {rid}")
        ids.add(rid)
        f = row["fields"]
        repo = github_repo(f["repository"]["value"])
        for fname, fact in f.items():
            prov = fact["provenance"]
            where = f"{name}: {fname}"
            if prov["tag"] == "INFERRED" and "reasoning" not in prov:
                errs.append(f"{where}: INFERRED needs reasoning")
            if prov["tag"] == "MEASURED" and "measuredBy" not in prov:
                errs.append(f"{where}: MEASURED needs measuredBy (command and log)")
            if prov["tag"] == "READ" and check_method(fname, prov) is None:
                errs.append(f"{where}: READ fact has no script check (needs quotes)")
            d = parse_date(prov["checkedOn"])
            if d is None:
                errs.append(f"{where}: checkedOn {prov['checkedOn']!r} is not a calendar date")
            elif not FIRST_DATE <= d <= today:
                errs.append(f"{where}: checkedOn {d} outside {FIRST_DATE} to today ({today})")
            if prov["source"].startswith("https://github.com/") and "commit" not in prov:
                errs.append(f"{where}: a GitHub source needs a commit")
            for q in prov.get("quotes", []):
                if len(norm(q["text"])) < 8:
                    errs.append(f"{where}: quote shorter than 8 characters after whitespace normalisation")
                if re.search(r"[\u2013\u2014]", q["text"]):
                    errs.append(f"{where}: quote carries an en or em dash; pick a shorter quote")
                if "commit" not in q and "commit" not in prov:
                    errs.append(f"{where}: quote has no commit")
                if "repo" not in q and not github_repo(prov["source"]):
                    errs.append(f"{where}: quote has no repo and the source is not a GitHub URL")
            if prov["tag"] == "READ" and prov["source"].startswith("https://github.com/") and not prov.get("quotes") \
                    and fname not in ("latestRelease", "repository"):
                errs.append(f"{where}: a READ fact from GitHub needs at least one quote")
        lic = f["license"]
        if lic["provenance"]["tag"] in ("READ", "INFERRED"):
            if not lic["provenance"].get("quotes"):
                errs.append(f"{name}: license needs quotes from a licence file or README")
            errs += [f"{name}: license: {e}" for e in licence_errors(lic["value"], lic["provenance"].get("quotes", []))]
        cr = f["creator"]
        if cr["provenance"]["tag"] == "READ":
            text = " ".join(norm(q["text"]) for q in cr["provenance"].get("quotes", [])).lower()
            for part in cr["value"].split("; "):
                if norm(part).lower() not in text:
                    errs.append(f"{name}: creator {part!r} not found in its quotes")
        rel = f["latestRelease"]["value"]
        if rel is not None:
            rd = parse_date(rel["publishedAt"])
            if rd is None:
                errs.append(f"{name}: latestRelease date {rel['publishedAt']!r} is not a calendar date")
            elif rd > (parse_date(f["latestRelease"]["provenance"]["checkedOn"]) or today):
                errs.append(f"{name}: latestRelease date {rd} after its check date")
        for kind, tags in f["techStack"]["value"].items():
            for t in tags:
                if t not in vocab:
                    errs.append(f"{name}: techStack.{kind} tag {t} not in schema/vocabulary.json")
        gp = f["gas"]["provenance"]
        if gp["source"] != GAS_SOURCE or gp.get("commit") != gas["commit"]:
            errs.append(f"{name}: gas provenance must be {GAS_SOURCE} at commit {gas['commit']}")
        for g in f["gas"]["value"]:
            src = gas["rows"].get(g["rowId"])
            if src is None:
                errs.append(f"{name}: gas row {g['rowId']} not in the eth-verifier-costs extract")
                continue
            attached.setdefault(g["rowId"], []).append(rid)
            want = (set(src) - GAS_ROW_ONLY) | {"rowId"}
            for k in sorted(want - set(g)):
                errs.append(f"{name}: gas {g['rowId']} lacks {k} (extract has {src[k]!r})")
            for k, v in g.items():
                if k == "rowId":
                    continue
                if k not in src or src.get(k) != v:
                    errs.append(f"{name}: gas {g['rowId']}.{k} = {v!r}, extract has {src.get(k)!r}")
        eb = f["ethbeatProject"]
        if eb["value"] is not None and "l2beat/l2beat" not in eb["provenance"]["source"]:
            errs.append(f"{name}: ethbeatProject must cite the l2beat/l2beat repository")
        if f["latestRelease"]["value"] is not None and repo and \
                not f["latestRelease"]["provenance"]["source"].startswith(f"https://github.com/{repo}/releases/tag/"):
            errs.append(f"{name}: latestRelease source must be the release page of {repo}")
        for path, s in own_strings(row):
            if path.endswith(".rowId"):
                continue
            for rx, why in BANNED:
                if re.search(rx, s):
                    errs.append(f"{name}{path}: {why}: {s[:80]!r}")
            for rx in deny:
                if re.search(rx, s, re.I):
                    errs.append(f"{name}{path}: local denylist term: {s[:80]!r}")
    for k, v in vocab.items():
        if k.split(".", 1)[0] != v["type"]:
            errs.append(f"vocabulary {k}: key prefix differs from type {v['type']}")
    from extract_gas import OWN_WORK_PATTERN
    own_work = load_json(OWN_WORK)["rows"]
    for gid, g in gas["rows"].items():
        ow = g.get("ownWork")
        if ow is None:
            if OWN_WORK_PATTERN.search(g.get("project", "")):
                errs.append(f"gas row {gid} names {g['project']!r} without an ownWork citation")
            continue
        if not re.fullmatch(r"[0-9a-f]{40}", str(ow.get("commit", ""))):
            errs.append(f"gas row {gid}: ownWork lacks a 40-hex commit")
        for k in ("repository", "status"):
            if not str(ow.get(k, "")).strip():
                errs.append(f"gas row {gid}: ownWork lacks {k}")
    for gid in sorted(set(own_work) | {k for k, g in gas["rows"].items() if "ownWork" in g}):
        ent, g = own_work.get(gid), gas["rows"].get(gid, {})
        want = None if ent is None else (ent["project"], {k: ent[k] for k in ("repository", "commit", "status")})
        if want != (g.get("project"), g.get("ownWork")):
            errs.append(f"gas row {gid}: project and ownWork differ from data/gas/own-work.json; re-run extract_gas.py")
    # The local denylist keeps Howl and lab names out of stack rows; own-work.json is where they are cited.
    for path, s in own_strings(own_work, "own-work.json"):
        for rx, why in BANNED:
            if re.search(rx, s):
                errs.append(f"{path}: {why}: {s[:80]!r}")
    unattached = load_json(UNATTACHED)
    for gid in gas["rows"]:
        n = len(attached.get(gid, []))
        if gid in unattached and n:
            errs.append(f"gas row {gid} is listed as unattached in data/gas/unattached.json but attached to "
                        + ", ".join(attached[gid]))
        elif gid not in unattached and n != 1:
            errs.append(f"gas row {gid} attached to {n} stacks; attach it to one or list it in data/gas/unattached.json")
    for gid in unattached:
        if gid not in gas["rows"]:
            errs.append(f"data/gas/unattached.json names {gid}, absent from the extract")
    if len(rows) != EXPECTED_ROWS:
        errs.append(f"{len(rows)} rows, expected {EXPECTED_ROWS}")
    facts = sum(len(r["fields"]) for _, r in rows if isinstance(r.get("fields"), dict))
    quotes = sum(len(x["provenance"].get("quotes", [])) for _, r in rows if isinstance(r.get("fields"), dict)
                 for x in r["fields"].values() if isinstance(x, dict) and isinstance(x.get("provenance"), dict))
    for e in errs:
        print("FAIL", e)
    print("local denylist:", f"{len(deny)} patterns applied" if deny_path else "none present")
    print(f"validate: {len(rows)} rows, {facts} facts, {quotes} quotes, {len(errs)} errors")
    return 1 if errs else 0


# ---------------------------------------------------------------- render
SNARK_TYPES = {"Groth16": "Groth16", "Plonk": "PLONK", "Fflonk": "FFLONK"}


def tag_names(tags, vocab, types):
    out = []
    for t in tags:
        v = vocab[t]
        if v["type"] not in types or t == "Other.DSL":
            continue
        kind = SNARK_TYPES.get(v["type"])
        out.append(f"{kind} ({v['name']})" if kind and v["name"] != kind else v["name"])
    return ", ".join(out)


def cell(s):
    return str(s).replace("|", "/").replace("\n", " ")


def gas_numbers(g):
    return (f"{x:,}" if isinstance(x, int) else ("-" if x is None else x) for x in (g["osaka"], g["glamsterdam"]))


def fmt_gas(g, gas):
    if "ownWork" in gas["rows"][g["rowId"]]:
        return f"{g['rowId']}: in the own-work table"
    o, gl = gas_numbers(g)
    gt = g.get("glamsterdamTag")
    return f"{g['rowId']}: {o} (Osaka), {gl} (Glamsterdam), {g['tag']}" + (f"; Glamsterdam {gt}" if gt else "")


def own_work_ref(ow):
    repo = ow["repository"]
    if repo.startswith("https://"):
        return f"[{github_repo(repo) or repo}]({repo}/tree/{ow['commit']}) at `{ow['commit'][:8]}`"
    return f"{repo} at development commit `{ow['commit'][:8]}`"


def render_own_work(rows, gas):
    stack = {g["rowId"]: r["name"] for _, r in rows for g in r["fields"]["gas"]["value"]}
    head = ("| Row | Stack row | Project | System | What is measured | Osaka | Glamsterdam | Tag | Source of the "
            "measured code | Status |\n|---|---|---|---|---|---|---|---|---|---|\n")
    lines = []
    for gid, g in sorted(gas["rows"].items()):
        ow = g.get("ownWork")
        if ow is None:
            continue
        o, gl = gas_numbers(g)
        lines.append("| " + " | ".join(cell(x) for x in [
            gid, stack.get(gid, "-"), g["project"], g["system"], g["scope"], o, gl, g["tag"], own_work_ref(ow),
            ow["status"]]) + " |")
    return head + "\n".join(lines) + "\n"


PROOF_TYPES = {"STARK", "Plonk", "Groth16", "Fflonk", "Other"}


def render_tables(rows, vocab, gas):
    head = ("| Stack | Category | Creator | Proof system | Field or curve | PCS | ISA | Final wrap | Trusted setups "
            "| Licence | Latest release | ETHBEAT | Verifier gas (eth-verifier-costs) |\n"
            "|---|---|---|---|---|---|---|---|---|---|---|---|---|\n")
    lines = []
    for _, r in rows:
        f = r["fields"]
        ts = f["techStack"]["value"]
        core, wrap = ts["core"], ts.get("finalWrap", [])
        rel = f["latestRelease"]["value"]
        eb = f["ethbeatProject"]["value"]
        setups = "; ".join(s["name"] for s in f["trustedSetups"]["value"]) or "none listed"
        gasc = "<br>".join(fmt_gas(g, gas) for g in f["gas"]["value"]) or "no row at this commit"
        lines.append("| " + " | ".join(cell(x) for x in [
            f"[{r['name']}]({f['repository']['value']})", f["category"]["value"], f["creator"]["value"],
            tag_names(core, vocab, PROOF_TYPES) or "-", tag_names(core, vocab, {"Field", "curve"}) or "-",
            tag_names(core, vocab, {"PCS"}) or "-", tag_names(core, vocab, {"ISA"}) or "-",
            tag_names(wrap, vocab, PROOF_TYPES | {"curve", "Field", "PCS"}) or "-", setups,
            f["license"]["value"], f"{rel['tag']} ({rel['publishedAt']})" if rel else "none published",
            f"[{eb}](https://ethbeat.org/zk-catalog/{eb})" if eb else "-", gasc]) + " |")
    return (head + "\n".join(lines) + "\n\n" + OWN_WORK_INTRO + "\n\n" + render_own_work(rows, gas))


OWN_WORK_INTRO = ("Own-work rows: eth-verifier-costs rows that measure Howl or its two companion labs, each with what "
                  "it measures and the commit of the measured code (`data/gas/own-work.json`). noir-groth16-bls12-381 is "
                  "public at the cited commit; howl-whir-evm is cited at its development commit, and its publication "
                  "is the next milestone.")


def render_detail(rows, gas):
    out = []
    for _, r in rows:
        out.append(f"## {r['name']} (`{r['id']}`)\n")
        out.append("| Field | Value | Tag | Source | Commit or block | Checked |\n|---|---|---|---|---|---|")
        for k, fact in r["fields"].items():
            p = fact["provenance"]
            v = fact["value"]
            if k == "gas":
                v = "; ".join(fmt_gas(g, gas) for g in v) or "no row at this commit"
            elif k == "techStack":
                v = "; ".join(f"{kk}: {', '.join(vv)}" for kk, vv in v.items())
            elif k == "trustedSetups":
                v = "; ".join(f"{s['name']}: {s['shortDescription']}" for s in v) or "none listed"
            elif k == "latestRelease":
                v = f"{v['tag']} ({v['publishedAt']})" if v else "none published"
            elif v is None:
                v = "-"
            ref = p.get("commit", "")
            if "block" in p:
                b = p["block"]
                ref = f"{b['chain']} blocks {b['from']} to {b['to']}"
            src = p["source"]
            src_md = f"[link]({src})" if src.startswith("https://") else f"`{src}`"
            out.append("| " + " | ".join(cell(x) for x in [k, v, p["tag"], src_md, f"`{ref}`" if ref else "-",
                                                         p["checkedOn"]]) + " |")
            for q in p.get("quotes", []):
                out.append(f"|  | quote, `{q['path']}`: \"{cell(q['text'])}\" |  |  |  |  |")
            if "reasoning" in p:
                out.append(f"|  | reasoning: {cell(p['reasoning'])} |  |  |  |  |")
            if "note" in p:
                out.append(f"|  | note: {cell(p['note'])} |  |  |  |  |")
        out.append("")
    return "\n".join(out)


def render(args):
    vocab, gas = load_json(VOCAB)["tags"], load_json(GAS)
    rows = load_rows()
    table = render_tables(rows, vocab, gas)
    cat = ("# Catalog\n\nGenerated by `python3 scripts/catalog.py render` from `data/rows/*.json`. Do not edit by hand.\n\n"
           f"Gas cells come from [eth-verifier-costs]({EVC_URL}), a companion dataset, at commit "
           f"`{gas['commit']}` ([`{gas['path']}`]({EVC_URL}/blob/{gas['commit']}/{gas['path']}), git blob "
           f"`{gas['gitBlob']}`). Osaka is mainnet's rule set on 2026-12-13, when eth-verifier-costs measured; "
           "Glamsterdam rules apply on Hoodi from 2026-12-15 19:12:24 UTC (EIP-7773).\n\n"
           + table + "\n# Per-field provenance\n\n" + render_detail(rows, gas))
    readme_p = os.path.join(ROOT, "README.md")
    with open(readme_p) as f:
        readme = f.read()
    start, end = "<!-- catalog:start -->", "<!-- catalog:end -->"
    if start not in readme or end not in readme:
        print("README.md lacks the catalog markers")
        return 1
    new_readme = readme.split(start)[0] + start + "\n" + table + end + readme.split(end, 1)[1]
    cat_p = os.path.join(ROOT, "CATALOG.md")
    old_cat = open(cat_p).read() if os.path.exists(cat_p) else ""
    if args.check:
        bad = [n for n, old, new in (("CATALOG.md", old_cat, cat), ("README.md", readme, new_readme)) if old != new]
        print("render --check:", "stale " + ", ".join(bad) if bad else "up to date")
        return 1 if bad else 0
    with open(cat_p, "w") as f:
        f.write(cat)
    with open(readme_p, "w") as f:
        f.write(new_readme)
    print(f"rendered {len(rows)} rows")
    return 0


# ---------------------------------------------------------------- verify-sources (network)
def verify_sources(args):
    from ghapi import raw, tag_commit, api
    results, fails = [], 0
    for p, row in load_rows():
        f = row["fields"]
        repo = github_repo(f["repository"]["value"])
        for fname, fact in f.items():
            prov = fact["provenance"]
            for q in prov.get("quotes", []):
                qrepo = q.get("repo") or github_repo(prov["source"])
                qcommit = q.get("commit", prov.get("commit"))
                data = raw(qrepo, qcommit, q["path"])
                ok = data is not None and len(norm(q["text"])) >= 8 and \
                    norm(q["text"]) in norm(data.decode("utf-8", "replace"))
                results.append({"row": row["id"], "field": fname, "check": "quote", "repo": qrepo,
                                "path": q["path"], "commit": qcommit, "ok": ok})
                fails += not ok
        rp = f["repository"]["provenance"]
        rcommit = rp.get("commit")
        paths = [q["path"] for x in f.values() for q in x["provenance"].get("quotes", [])
                 if (q.get("repo") or github_repo(x["provenance"]["source"])) == repo
                 and q.get("commit", x["provenance"].get("commit")) == rcommit]
        rpath = paths[0] if paths else "README.md"
        ok = github_repo(rp["source"]) == repo and rcommit is not None and raw(repo, rcommit, rpath) is not None
        results.append({"row": row["id"], "field": "repository", "check": "commit readable", "repo": repo,
                        "path": rpath, "commit": rcommit, "ok": ok})
        fails += not ok
        rel = f["latestRelease"]
        if rel["value"] is not None:
            tc = tag_commit(repo, rel["value"]["tag"])
            info = api(f"repos/{repo}/releases/tags/{rel['value']['tag']}")
            ok = tc == rel["provenance"].get("commit") and info is not None and \
                info["published_at"][:10] == rel["value"]["publishedAt"]
            results.append({"row": row["id"], "field": "latestRelease", "check": "tag commit and date",
                            "repo": repo, "tag": rel["value"]["tag"], "ok": ok})
            fails += not ok
        else:
            info = api(f"repos/{repo}/releases/latest", use_cache=not args.fresh)
            ok = info is None
            results.append({"row": row["id"], "field": "latestRelease", "check": "no release published",
                            "repo": repo, "ok": ok})
            fails += not ok
    if args.latest:
        for p, row in load_rows():
            f = row["fields"]
            repo = github_repo(f["repository"]["value"])
            info = api(f"repos/{repo}/releases/latest", use_cache=False)
            now = info["tag_name"] if info else None
            then = f["latestRelease"]["value"]["tag"] if f["latestRelease"]["value"] else None
            if now != then:
                print(f"NEWER {row['id']}: latest release is now {now}, catalog has {then}")
    for r in results:
        if not r["ok"]:
            print("FAIL", json.dumps(r))
    summary = {"checkedOn": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d"),
               "checks": len(results), "passed": len(results) - fails, "results": results}
    if args.report:
        out = os.path.join(ROOT, "results", "verify-sources.json")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, "w") as fh:
            json.dump(summary, fh, indent=1)
            fh.write("\n")
    print(f"verify-sources: {len(results) - fails} of {len(results)} checks pass")
    return 1 if fails else 0


# ---------------------------------------------------------------- verify-gas (needs an eth-verifier-costs checkout)
def verify_gas(args):
    import hashlib
    import subprocess
    from extract_gas import extract, load_own_work
    gas = load_json(GAS)
    git = lambda *a: subprocess.run(["git", "-C", args.checkout, *a], capture_output=True)
    problems = []
    blob = git("rev-parse", f"{gas['commit']}:{gas['path']}")
    if blob.returncode != 0:
        problems.append(f"commit {gas['commit']} or {gas['path']} absent from the checkout")
    else:
        b = blob.stdout.decode().strip()
        if b != gas["gitBlob"]:
            problems.append(f"{gas['path']} at {gas['commit']} is blob {b}, extract records {gas['gitBlob']}")
        content = git("cat-file", "blob", b).stdout
        rehash = hashlib.sha1(b"blob %d\0" % len(content) + content).hexdigest()
        if rehash != gas["gitBlob"]:
            problems.append(f"content re-hashes to {rehash}, extract records {gas['gitBlob']}")
        try:
            derived = extract(json.loads(content), gas["commit"], b, load_own_work())
        except ValueError as e:
            derived = None
            problems.append(str(e))
    if blob.returncode == 0 and derived is not None:
        with open(GAS, "rb") as fh:
            on_disk = fh.read()
        if (json.dumps(derived, indent=1, sort_keys=True) + "\n").encode() != on_disk:
            problems.append("data/gas/eth-verifier-costs.json differs from the re-derived extract byte for byte")
            for k in sorted(set(derived["rows"]) | set(gas["rows"])):
                if derived["rows"].get(k) != gas["rows"].get(k):
                    problems.append(f"row {k} differs from the re-derived extract")
            if {k: v for k, v in derived.items() if k != "rows"} != {k: v for k, v in gas.items() if k != "rows"}:
                problems.append("extract header differs from the re-derived one")
    for x in problems:
        print("FAIL", x)
    print(f"verify-gas: extract at {gas['commit'][:8]} (blob {gas['gitBlob'][:8]}, {len(gas['rows'])} rows) "
          + ("re-derived byte for byte" if not problems else f"{len(problems)} problems"))
    return 1 if problems else 0


# ---------------------------------------------------------------- linkcheck (network)
def collect_urls():
    urls = set()
    for _, row in load_rows():
        for path, s in own_strings(row):
            for u in re.findall(r"https://[^\s)\"']+", s):
                urls.add(u.rstrip(".,;"))
        for fact in row["fields"].values():
            p = fact["provenance"]
            for q in p.get("quotes", []):
                repo = q.get("repo") or github_repo(p["source"])
                urls.add(f"https://github.com/{repo}/blob/{q.get('commit', p.get('commit'))}/{q['path']}")
    for _, row in load_rows():
        eb = row["fields"]["ethbeatProject"]["value"]
        if eb:
            urls.add(f"https://ethbeat.org/zk-catalog/{eb}")
    gas = load_json(GAS)
    for r in gas["rows"].values():
        if "upstreamSource" in r:
            urls.add(r["upstreamSource"].split(" ")[0])
        ow = r.get("ownWork")
        if ow and ow["repository"].startswith("https://"):
            urls.add(f"{ow['repository']}/tree/{ow['commit']}")
    return sorted(urls)


def linkcheck(args):
    urls = collect_urls()
    from ghapi import _cache_path
    fails = []
    for u in urls:
        cp = _cache_path("link:" + u)
        if not args.fresh and os.path.exists(cp):
            code = int(open(cp).read())
        else:
            code = 0
            for method in ("HEAD", "GET"):
                req = urllib.request.Request(u, method=method, headers={"User-Agent": "zk-stack-catalog linkcheck"})
                try:
                    with urllib.request.urlopen(req, timeout=30) as resp:
                        code = resp.status
                except urllib.error.HTTPError as e:
                    code = e.code
                except Exception:
                    code = -1
                if code == 200:
                    break
            with open(cp, "w") as fh:
                fh.write(str(code))
        if code != 200:
            fails.append((u, code))
    for u, c in fails:
        print(f"FAIL {c} {u}")
    print(f"linkcheck: {len(urls) - len(fails)} of {len(urls)} URLs answer 200")
    if not args.report:
        return 1 if fails else 0
    out = os.path.join(ROOT, "results", "linkcheck.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as fh:
        json.dump({"checkedOn": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d"),
                   "urls": len(urls), "ok": len(urls) - len(fails),
                   "failures": [{"url": u, "status": c} for u, c in fails]}, fh, indent=1)
        fh.write("\n")
    return 1 if fails else 0


def stats(args):
    rows = [r for _, r in load_rows()]
    gas = load_json(GAS)["rows"]
    tags = {}
    for r in rows:
        for fact in r["fields"].values():
            t = fact["provenance"]["tag"]
            tags[t] = tags.get(t, 0) + 1
    attached = [g["rowId"] for r in rows for g in r["fields"]["gas"]["value"]]
    eb = [r["id"] for r in rows if r["fields"]["ethbeatProject"]["value"]]
    print(f"rows: {len(rows)}")
    print(f"facts: {sum(len(r['fields']) for r in rows)} (by provenance tag: "
          + ", ".join(f"{k} {v}" for k, v in sorted(tags.items())) + ")")
    print(f"gas rows by dataset tag: " + ", ".join(
        f"{t} {sum(1 for a in attached if gas[a]['tag'] == t)}" for t in ("MEASURED", "READ")))
    methods = {}
    for r in rows:
        for fname, fact in r["fields"].items():
            m = check_method(fname, fact["provenance"])
            if fact["provenance"]["tag"] == "READ":
                methods[m] = methods.get(m, 0) + 1
    lic = sum(1 for r in rows if r["fields"]["license"]["provenance"].get("quotes")
              and not licence_errors(r["fields"]["license"]["value"], r["fields"]["license"]["provenance"]["quotes"]))
    cre = [r for r in rows if r["fields"]["creator"]["provenance"]["tag"] == "READ"]
    print(f"values bound to their quotes by validate: license {lic} of {len(rows)}, creator {len(cre)} of {len(rows)} "
          f"(the READ ones)")
    print("READ facts by script check: " + ", ".join(f"{k} {v}" for k, v in sorted(methods.items(), key=str)))
    print(f"quotes: {sum(len(f['provenance'].get('quotes', [])) for r in rows for f in r['fields'].values())}")
    print(f"ETHBEAT cross-links: {len(eb)} of {len(rows)} ({', '.join(eb)})")
    print(f"rows with a gas cell: {sum(1 for r in rows if r['fields']['gas']['value'])} of {len(rows)}")
    print(f"eth-verifier-costs rows attached: {len(set(attached))} of {len(gas)}; unattached: "
          + ", ".join(sorted(set(gas) - set(attached))))
    own = {k: g["ownWork"] for k, g in gas.items() if "ownWork" in g}
    print(f"own-work rows (Howl or its companion labs) with repository, commit and status: {len(own)} of {len(gas)} "
          f"({sum(1 for k in own if k in attached)} attached; lab development commits "
          f"{sum(1 for o in own.values() if not o['repository'].startswith('https://'))}, public commits "
          f"{sum(1 for o in own.values() if o['repository'].startswith('https://'))})")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("validate")
    sub.add_parser("stats")
    r = sub.add_parser("render")
    r.add_argument("--check", action="store_true")
    v = sub.add_parser("verify-sources")
    v.add_argument("--fresh", action="store_true", help="ignore the response cache")
    v.add_argument("--latest", action="store_true", help="also report releases newer than the catalog")
    v.add_argument("--report", action="store_true", help="write results/verify-sources.json")
    g = sub.add_parser("verify-gas")
    g.add_argument("checkout", help="path to an eth-verifier-costs git checkout")
    lc = sub.add_parser("linkcheck")
    lc.add_argument("--fresh", action="store_true", help="ignore the response cache")
    lc.add_argument("--report", action="store_true", help="write results/linkcheck.json")
    a = ap.parse_args()
    from ghapi import RateLimited
    try:
        return {"validate": validate, "stats": stats, "render": render, "verify-sources": verify_sources, "verify-gas": verify_gas,
                "linkcheck": linkcheck}[a.cmd](a)
    except RateLimited as e:
        print("FAIL", e)
        return 2


if __name__ == "__main__":
    sys.exit(main())
