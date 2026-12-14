"""Record repository facts from the GitHub API: default branch head, detected licence at that head, latest
release tag, its date and the commit it points to. Writes data/snapshots/github.json.

usage: python3 scripts/snapshot_github.py [--date YYYY-MM-DD]
"""
import argparse
import datetime
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from ghapi import api, tag_commit  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")


def repos_from_rows():
    out = set()
    for p in glob.glob(os.path.join(ROOT, "data", "rows", "*.json")):
        with open(p) as f:
            row = json.load(f)
        out.add(row["fields"]["repository"]["value"].removeprefix("https://github.com/"))
    return sorted(out)


def snapshot(repo):
    meta = api(f"repos/{repo}", use_cache=False)
    branch = meta["default_branch"]
    head = api(f"repos/{repo}/commits/{branch}", use_cache=False)["sha"]
    lic = api(f"repos/{repo}/license?ref={head}", use_cache=False)
    rel = api(f"repos/{repo}/releases/latest", use_cache=False)
    out = {"repo": meta["full_name"], "defaultBranch": branch, "head": head,
           "licenseDetected": (lic or {}).get("license", {}).get("spdx_id", "none") if lic else "none",
           "archived": meta["archived"], "latestRelease": None}
    if rel:
        out["latestRelease"] = {"tag": rel["tag_name"], "publishedAt": rel["published_at"][:10],
                                "commit": tag_commit(repo, rel["tag_name"])}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d"))
    ap.add_argument("repos", nargs="*")
    a = ap.parse_args()
    repos = a.repos or repos_from_rows()
    snap = {"takenOn": a.date, "repos": {}}
    for r in repos:
        snap["repos"][r] = snapshot(r)
        print(json.dumps(snap["repos"][r]))
    os.makedirs(os.path.join(ROOT, "data", "snapshots"), exist_ok=True)
    with open(os.path.join(ROOT, "data", "snapshots", "github.json"), "w") as f:
        json.dump(snap, f, indent=1, sort_keys=True)
        f.write("\n")


if __name__ == "__main__":
    main()
