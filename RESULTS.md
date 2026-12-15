# RESULTS

Tags: **MEASURED** (run here; command and output named), **DERIVED** (arithmetic on measured inputs, formula shown),
**READ** (from a cited source with link and date), **INFERRED** (reasoning). Checks ran on 2026-12-14 (UTC); the link check ran on 2026-12-15.

## 1. Coverage of the dataset (MEASURED, `python3 scripts/catalog.py stats` and `validate`)

| Quantity | Value |
|---|---|
| Rows | 20 |
| Facts | 220 (11 per row) |
| Facts with tag, source, a valid check date and a commit or block | 220 of 220 |
| Facts by provenance tag | READ 172, INFERRED 48 |
| READ facts by script check | quote 113, release API 20, repository read 19, gas cell 20 (172 of 172) |
| Quotes attached to facts | 252 |
| Licence values supported by their quotes | 20 of 20 |
| READ creator values found in their quotes | 17 of 17 (3 creators are INFERRED, with reasoning) |
| Schema, provenance, binding, vocabulary, gas-cell, date and wording errors | 0 |
| Rows cross-linked to an ETHBEAT project | 6 of 20 (airbender, barretenberg, openvm, risc0, sp1, stwo) |
| Rows with at least one gas cell | 7 of 20 |
| eth-verifier-costs rows attached to a stack | 14 of 17; the other 3 are listed with a reason in `data/gas/unattached.json` |
| Attached gas rows by the dataset's own tag | MEASURED 10, READ 4 |
| eth-verifier-costs rows measuring Howl or its two companion labs, with repository, commit and status | 8 of 17 (6 attached; all 8 cite a public commit) |

Field-level facts are READ or INFERRED: the catalog reads its facts. MEASURED appears inside the gas cells, where it
is the tag eth-verifier-costs gives a row it re-derived from transactions or simulations. `validate` requires a
field-level MEASURED fact to name its command and log in `measuredBy`.

The three unattached eth-verifier-costs rows: `howl-ultrahonk-withdraw` and `howl-ultrahonk-transfer` measure whole
pool transactions (the verifier-only rows of the same proofs are attached to Barretenberg instead), and
`sol-whir-p3-koalabear-quintic` verifies a WHIR implementation (whir-p3) that is not a row here.

### What the scripts check, and what a reader checks

- Script checks, every run: each fact's provenance; each quote's presence in its file at its commit (after
  whitespace normalisation, at least 8 characters); each repository commit readable; each release tag's commit and
  date; each gas cell equal to the extract, key for key; licence ids supported by the licence quotes (MIT, Apache-2.0
  and GPL-3.0 each need their own wording in a quote); READ creator names present in the creator quotes.
- Read by hand against the quotes printed beside them in CATALOG.md: the values of `category`, `proofSystemInfo`,
  `techStack`, `trustedSetups`, `evmVerifier` and `ethbeatProject`. A quote shows where a value comes from; for these
  six fields no script confirms that the value restates the quote.

## 2. Source re-check (MEASURED, `python3 scripts/catalog.py verify-sources --fresh --report`)

`results/verify-sources.json`: **292 of 292 checks pass**.
- 252 of 252 quotes found in their file at the pinned commit (whitespace-normalised substring match).
- 20 of 20 repository commits readable at the pinned commit (one quoted file, or README.md, fetched from it).
- 17 of 17 latest-release facts: the tag points to the recorded commit and the release date matches.
- 3 of 3 rows without a GitHub release (halo2, binius64, jolt): the releases API still answers 404.

With an empty cache the run made 41 API requests and 68 raw file reads (109 cache entries).
`verify-sources --latest` also lists releases published after the check date; that is the update routine (see
REPRODUCE.md).

## 3. Gas extract and link check (MEASURED)

- `python3 scripts/catalog.py verify-gas <eth-verifier-costs checkout>`:
  [`rows/table.json`](https://github.com/hisoka-io/eth-verifier-costs/blob/6934ccb1596fd52f603a9ae1f451fbebe238db45/rows/table.json)
  at commit `6934ccb` is git blob `e8c4a9e6`, its content re-hashes to the same id, and re-running the extraction on
  it (with `data/gas/own-work.json` applied) reproduces `data/gas/eth-verifier-costs.json` byte for byte.
  eth-verifier-costs is public at [hisoka-io/eth-verifier-costs](https://github.com/hisoka-io/eth-verifier-costs), so
  anyone can run this check on a clone.
- Own-work rows: 8 of the 17 dataset rows measure Howl (4, hisoka-io/darkpool at `b17ae056`, public) or its two
  companion labs (2 from
  [noir-groth16-bls12-381](https://github.com/hisoka-io/noir-groth16-bls12-381/tree/acee1e77ba37ffa7e26e27d06a882894ace4e2a6),
  public at `acee1e77`, and 2 from the folder
  [howl-whir-evm](https://github.com/hisoka-io/howl-research/tree/f4122d2d7a7af3e5b0eb4f204768ccb4ebc98445/howl-whir-evm)
  of hisoka-io/howl-research, public at `f4122d2d`). The extraction replaces the dataset's project text on these rows
  with the text in `data/gas/own-work.json` plus an `ownWork` citation and stops on any dataset row that names Howl,
  Hisoka or a lab without an entry. The rendered catalog lists them in their own table, each with its system, what it
  measures and the commit of the measured code.
- The two howl-whir-evm cells (Osaka 39,419,946 and 50,144,895; Glamsterdam 39,743,760 and 50,474,025) are
  eth-verifier-costs's replay of flows saved on an earlier build of that verifier (its RESULTS.md section 3), and stay
  as the dataset reports them. The folder at `f4122d2d` reports, for one flow with the final verify() call included,
  39,705,413 (transfer) and 50,464,775 (withdraw) under Glamsterdam rules on Sepolia and 39,381,599 and 50,135,645
  under Osaka rules (READ, [`howl-whir-evm/RESULTS.md`](https://github.com/hisoka-io/howl-research/blob/f4122d2d7a7af3e5b0eb4f204768ccb4ebc98445/howl-whir-evm/RESULTS.md) lines 61, 62, 92 and
  93, 2026-12-15); the withdraw flow reads 50.5M to 52.3M over the proofs that folder measured (line 82).
- `python3 scripts/catalog.py linkcheck --fresh --report`, `results/linkcheck.json`: **121 of 121 URLs answer HTTP
  200** on 2026-12-15 (sources, repositories, release pages, the six ETHBEAT project pages, one blob URL per quoted
  file at its commit, and the commit of each own-work repository).

## 4. The checks can fail (MEASURED, `bash tests/plant-check.sh --network --gas <checkout>`)

100 of 100 steps as expected: each of 50 planted defects turns its check red with the expected FAIL line, and after
restoring every touched file (sha256 equal to the original) the check is green again.
- Offline (38): a fact without provenance; provenance without commit or block, without source, with a tag outside
  MEASURED/READ/INFERRED; INFERRED without reasoning; MEASURED without measuredBy; a READ fact from GitHub without a
  quote; a READ fact with no script check; a whitespace-only quote; a licence value its quotes do not support; a
  licence id without an evidence rule; a creator absent from its quotes; an impossible check date; a future check
  date; a release dated after its check; a missing field; a gas cell differing from the extract; a gas cell lacking a
  key the extract carries; a gas cell dropped from a stack; a gas row both attached and listed as unattached; a gas
  row absent from the extract; gas cited at another commit; a tag outside the vocabulary; a verdict word; a ranking
  word; a superlative with a recommendation phrase; a priority claim; a post-quantum security claim; a security-level
  claim; a denylist term (a canary pattern in `tests/canary-denylist.txt`); an em dash inside a quote; a row id
  differing from its file name; an edited gas extract; a hand-edited README table; a lab label in the extract without
  an `ownWork` citation; an `ownWork` citation without a commit; `own-work.json` disagreeing with the extract; a
  ranking word in `own-work.json`.
- Gas re-derivation (6, needs an eth-verifier-costs checkout): the extract and a row edited together (which
  `validate` alone accepts), an edited blob id, a commit the dataset lacks, own-work text changed without
  re-extraction, an own-work entry for a row the dataset lacks, a dataset row naming Howl with its own-work entry
  removed.
- Network (6): a quote absent from its source, a whitespace-only quote, a quote read at a made-up commit, a made-up
  repository commit, a release tag on a wrong commit, a wrong release date.

`validate` also applies a local wording denylist when `CATALOG_DENYLIST` names a file or `.local/denylist.txt`
exists; neither is part of the repository, and the canary case above shows the mechanism.

## 5. Field-level observations, as read (READ, dates in each row)

These are facts the re-check surfaced against older descriptions of the same stacks; each is cited in its row.
- leanVM's README at `59d879e6` lists a 192-bit binary field (degree-3 tower over the 64-bit field) and the WHIR
  PCS. The two leanVM gas rows in eth-verifier-costs were read at upstream commits b82359ec and e03a0000, so they may
  describe an earlier format (noted in the row).
- OpenVM's recursion documentation at `df4e8c5c` describes SWIRL proofs (GKR, stacking, WHIR) over the BabyBear
  quartic extension; ETHBEAT's OpenVM prover entry lists a Halo2 KZG final wrap over BN254. Both are recorded, each
  with its source.
- snarkjs's README at `f4f9035f` supports `bls12381` alongside `bn128` for its ceremonies and keys.
- Stwo's README at `d5a6afa9` names starkware-libs/proving as the home of new development.
- Airbender: ETHBEAT lists an FFLONK BN254 final wrap; eth-verifier-costs reads a GKR + WHIR verifier for Airbender v3
  in era-contracts PR 2760, open when it was read.

## 6. Scope

- 20 rows, chosen as stacks with a public repository that can be re-read at a commit. OpenVM is listed in place of
  Ligetron, whose README at the check date states its build steps rather than its proof system.
- This version records proof systems, fields, commitments and setups. Audit and formal verification links are a
  next milestone, using ETHBEAT's `audits` and `formalVerificationLinks` names. A column for each stack's
  cryptographic assumption family (hash-based, pairing-based, discrete-log) is another candidate milestone;
  security parameters stay with each stack's own documentation.
- Gas cells are copied from eth-verifier-costs and keep its scope text: verifier-only calls and whole transactions
  are both present, so cells are comparable only within the same scope.
