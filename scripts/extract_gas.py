"""Extract the verifier gas rows of an eth-verifier-costs checkout into data/gas/eth-verifier-costs.json.

Read only: it runs `git rev-parse` and `git cat-file` in the checkout and reads the committed rows/table.json
(never the working tree). The extract records the commit and the git blob id of rows/table.json, so every gas
cell in the catalog can be traced to one file at one commit; `catalog.py verify-gas` re-derives it.

Rows that measure Howl or its companion labs take their project text and an `ownWork` citation (repository,
commit, status) from data/gas/own-work.json. A dataset row whose project names Howl, Hisoka or a lab and has no entry
there stops the extraction, so no such label reaches the catalog without a citation.

usage: python3 scripts/extract_gas.py <path to eth-verifier-costs checkout> [commit, default HEAD]
"""
import json
import re
import os
import subprocess
import sys

KEEP = ["tag", "project", "system", "scope", "transactions", "calldataBytes", "osaka", "glamsterdam", "glamsterdamTag"]
PATH = "rows/table.json"
OWN_WORK = os.path.join(os.path.dirname(__file__), "..", "data", "gas", "own-work.json")
OWN_WORK_PATTERN = re.compile(r"(?i)\bhowl\b|\bhisoka\b|\blab\b")


def load_own_work():
    with open(OWN_WORK) as f:
        return json.load(f)["rows"]


def extract(table, commit, blob, own_work):
    rows = {}
    for r in table["rows"]:
        out = {k: r[k] for k in KEEP if k in r}
        own = own_work.get(r["id"])
        if own is not None:
            out["project"] = own["project"]
            out["ownWork"] = {k: own[k] for k in ("repository", "commit", "status")}
        elif OWN_WORK_PATTERN.search(r.get("project", "")):
            raise ValueError(f"row {r['id']} names {r['project']!r}; add it to data/gas/own-work.json with its "
                             "repository, commit and status")
        src = r.get("source")
        # Long hex values (transaction hashes, page digests) stay in the dataset itself, reached by commit.
        if isinstance(src, str) and src.startswith("https://") and not re.search(r"[0-9a-fA-F]{40}", src):
            out["upstreamSource"] = src
        rows[r["id"]] = out
    absent = sorted(set(own_work) - set(rows))
    if absent:
        raise ValueError(f"data/gas/own-work.json names {', '.join(absent)}, absent from {PATH} at {commit}")
    return {"dataset": "eth-verifier-costs", "commit": commit, "path": PATH, "gitBlob": blob, "rows": rows}


def main():
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    evc = sys.argv[1]
    git = lambda *a: subprocess.run(["git", "-C", evc, *a], check=True, capture_output=True).stdout
    commit = git("rev-parse", (sys.argv[2] if len(sys.argv) == 3 else "HEAD") + "^{commit}").decode().strip()
    blob = git("rev-parse", f"{commit}:{PATH}").decode().strip()
    table = json.loads(git("cat-file", "blob", blob))
    doc = extract(table, commit, blob, load_own_work())
    dst = os.path.join(os.path.dirname(__file__), "..", "data", "gas", "eth-verifier-costs.json")
    with open(dst, "w") as f:
        json.dump(doc, f, indent=1, sort_keys=True)
        f.write("\n")
    print(f"wrote {len(doc['rows'])} rows from {commit} ({PATH} blob {blob})")


if __name__ == "__main__":
    main()
