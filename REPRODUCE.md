# REPRODUCE

Requirements: `git`, Python 3.9 or later (standard library only; run on 3.9.25, 3.12.3 and 3.15.2). Network checks
read GitHub; with the `gh` CLI installed they use its login, otherwise anonymous HTTPS (GitHub allows 60 API requests
per hour per IP anonymously; a full `verify-sources` run with an empty cache made 41 API requests and 68 raw file
reads on 2026-12-14). When the limit is reached the run stops with `FAIL GitHub rate limit reached ...`, the reset
time and exit status 2; a second anonymous run within the hour can reach it. Responses are cached in `.cache/`
(ignored by git, or the directory named by `CATALOG_CACHE`), so a re-run resumes; delete it or pass `--fresh` to
fetch again.

## Offline (seconds)

```sh
python3 scripts/catalog.py validate        # expect: validate: 20 rows, 220 facts, 252 quotes, 0 errors
python3 scripts/catalog.py stats           # the counts in RESULTS.md section 1
python3 scripts/catalog.py render --check  # expect: render --check: up to date
bash tests/plant-check.sh                  # expect: plant-check: 76 ok, 0 wrong
```

## Network (a few minutes)

```sh
python3 scripts/catalog.py verify-sources  # expect: verify-sources: 292 of 292 checks pass
python3 scripts/catalog.py linkcheck       # expect: linkcheck: 121 of 121 URLs answer 200
bash tests/plant-check.sh --network        # expect: plant-check: 88 ok, 0 wrong
```

## Gas extract (needs a clone of [hisoka-io/eth-verifier-costs](https://github.com/hisoka-io/eth-verifier-costs) holding commit `6934ccb`)

```sh
python3 scripts/catalog.py verify-gas <checkout>        # expect: re-derived byte for byte
bash tests/plant-check.sh --gas <checkout>              # expect: plant-check: 88 ok, 0 wrong
```

`verify-gas` reads `rows/table.json` at the commit the extract cites (never the working tree), re-hashes it as a git
blob, re-runs the extraction (applying `data/gas/own-work.json`) and compares the result with
`data/gas/eth-verifier-costs.json` byte for byte.

## Moving to a newer eth-verifier-costs commit

`python3 scripts/extract_gas.py <checkout> <commit>`; set every row's gas provenance `commit` to that commit; update
the commit in README.md, RESULTS.md, SOURCES.md and NOTICE; `render`; `validate`; `verify-gas <checkout>`. The same
applies to the companion labs in `data/gas/own-work.json`: noir-groth16-bls12-381 and the howl-whir-evm folder of
hisoka-io/howl-research are public at their entries' commits, and a newer commit of either goes into its entry,
followed by `extract_gas.py`, `render` and `validate`.

Add `--report` to `verify-sources` or `linkcheck` to rewrite `results/verify-sources.json` or `results/linkcheck.json`.
A result can drift after the check date when an upstream file moves or a page goes away; the pinned commits keep
every quote re-readable, so a quote check fails only if GitHub stops serving that commit.

## Updating the catalog

1. `python3 scripts/catalog.py verify-sources --latest` lists rows whose repository has published a newer release.
2. `python3 scripts/snapshot_github.py` records new default-branch heads and latest releases in
   `data/snapshots/github.json`.
3. Edit the affected rows in `data/rows/`: move the commit, re-read each quoted file at the new commit, change values
   and quotes, set `checkedOn`.
4. To take newer gas numbers: `python3 scripts/extract_gas.py <path to an eth-verifier-costs checkout>` rewrites
   `data/gas/eth-verifier-costs.json` from that checkout's committed `rows/table.json`; then move every row's gas
   provenance to the new commit. `validate` fails until gas cells and commits agree, and `verify-gas` confirms the
   extract against the checkout.
5. `python3 scripts/catalog.py render`, then the offline and network checks above.

## What each check does

- `validate`: interprets `schema/row.schema.json` (types, required keys, enums, patterns, `$ref`, `oneOf`, `anyOf`),
  then checks that every fact has provenance with a commit or block and a real check date not after the run; that each
  READ fact has a script check (quotes, or the release API, repository read or gas cell for those three fields); that
  INFERRED facts carry reasoning and MEASURED facts name `measuredBy`; that quotes keep 8 characters after whitespace
  normalisation; that licence ids are supported by the licence quotes and READ creators appear in the creator quotes;
  that every techStack tag is in `schema/vocabulary.json`; that every gas cell equals the eth-verifier-costs extract
  at the cited commit, key for key; that every extract row sits on one stack or in `data/gas/unattached.json`; that
  every extract row naming Howl, Hisoka or a lab carries an `ownWork` citation (repository, 40-hex commit, status)
  equal to `data/gas/own-work.json`; that ids match file names; and a wording gate over the catalog's own text
  (verdict words, ranking words and superlatives, priority claims, banned phrases, security-level claims, en and em
  dashes; quotes are exempt except for dashes). A local denylist file (`CATALOG_DENYLIST`, or `.local/denylist.txt`)
  adds patterns without putting them in the repository.
- `verify-sources`: fetches each quoted file at its commit from raw.githubusercontent.com and checks the quote is a
  substring after whitespace normalisation; reads each repository at its pinned commit; resolves each latest-release
  tag to its commit and compares it and the release date; confirms that rows recorded without a release still have
  none.
- `linkcheck`: HEAD (then GET) on every URL in the data and one blob URL per quoted file.
- `tests/plant-check.sh`: plants one defect per case, expects the check to fail with that case's FAIL line,
  restores every touched file and compares sha256, expects the check to pass.
