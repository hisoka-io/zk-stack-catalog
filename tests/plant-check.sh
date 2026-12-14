#!/usr/bin/env bash
# Shows that each check can fail for its own reason: plant one defect, expect the check to exit non-zero with
# the expected FAIL line, restore every touched file byte for byte (sha256 compared), expect the check to pass.
# usage: bash tests/plant-check.sh [--network] [--gas <eth-verifier-costs checkout>]
#   --network adds the quote, repository and release cases; --gas adds the gas re-derivation cases.
set -u
cd "$(dirname "$0")/.."
NETWORK=0; GAS_CHECKOUT=""
while [ $# -gt 0 ]; do
  case $1 in
    --network) NETWORK=1 ;;
    --gas) GAS_CHECKOUT=$2; shift ;;
    *) echo "unknown option $1"; exit 2 ;;
  esac
  shift
done
pass=0; fail=0
OUT=$(mktemp); trap 'rm -f "$OUT"' EXIT
# A canary denylist keeps the run independent of any local denylist and shows the mechanism works.
export CATALOG_DENYLIST=tests/canary-denylist.txt

mutate() {  # mutate <file> <python statements on d>
  python3 - "$1" "$2" <<'PY'
import json, sys
p, expr = sys.argv[1], sys.argv[2]
d = json.load(open(p))
exec(expr)
json.dump(d, open(p, "w"), indent=1, ensure_ascii=False)
open(p, "a").write("\n")
PY
}

# case_run <name> <check command> <expected ERE in the red output> <file> <mutation> [<file> <mutation> ...]
# A mutation is python statements on d, or 'sed:<expr>'.
case_run() {
  local name=$1 cmd=$2 expect=$3 i f how; shift 3
  local -a files=() muts=() before=()
  while [ $# -gt 0 ]; do files+=("$1"); muts+=("$2"); shift 2; done
  for i in "${!files[@]}"; do
    f=${files[$i]}; before[$i]=$(sha256sum "$f" | cut -d' ' -f1); cp "$f" "$f.orig"
  done
  for i in "${!files[@]}"; do
    f=${files[$i]}; how=${muts[$i]}
    if [[ $how == sed:* ]]; then sed -i "${how#sed:}" "$f"; else mutate "$f" "$how"; fi
  done
  if bash -c "$cmd" >"$OUT" 2>&1; then echo "WRONG $name: check passed with the plant"; fail=$((fail+1))
  elif ! grep -Eq "$expect" "$OUT"; then
    echo "WRONG $name: red, but without the expected line /$expect/:"; sed 's/^/      /' "$OUT" | head -5
    fail=$((fail+1))
  else echo "ok    $name: red, $(grep -Em1 "$expect" "$OUT" | cut -c1-110)"; pass=$((pass+1)); fi
  local restored=1
  for i in "${!files[@]}"; do
    f=${files[$i]}; mv "$f.orig" "$f"
    [ "$(sha256sum "$f" | cut -d' ' -f1)" = "${before[$i]}" ] || restored=0
  done
  if [ $restored = 0 ]; then echo "WRONG $name: restore differs"; fail=$((fail+1)); return; fi
  if bash -c "$cmd" >/dev/null 2>&1; then echo "ok    $name: green after restore"; pass=$((pass+1))
  else echo "WRONG $name: red after restore"; fail=$((fail+1)); fi
}

V="python3 scripts/catalog.py validate"
case_run "fact without provenance" "$V" "category: missing provenance" \
  data/rows/noir.json 'del d["fields"]["category"]["provenance"]'
case_run "provenance without commit or block" "$V" "anyOf matched 0" \
  data/rows/whir.json 'del d["fields"]["creator"]["provenance"]["commit"]'
case_run "provenance without source" "$V" "provenance: missing source" \
  data/rows/jolt.json 'del d["fields"]["license"]["provenance"]["source"]'
case_run "provenance tag outside MEASURED/READ/INFERRED" "$V" "'DERIVED' not in" \
  data/rows/sp1.json 'd["fields"]["category"]["provenance"]["tag"]="DERIVED"'
case_run "INFERRED without reasoning" "$V" "INFERRED needs reasoning" \
  data/rows/cairo.json 'del d["fields"]["creator"]["provenance"]["reasoning"]'
case_run "MEASURED without measuredBy" "$V" "MEASURED needs measuredBy" \
  data/rows/stwo.json 'd["fields"]["category"]["provenance"]["tag"]="MEASURED"'
case_run "READ from GitHub without a quote" "$V" "needs at least one quote" \
  data/rows/gnark.json 'd["fields"]["evmVerifier"]["provenance"]["quotes"]=[]'
case_run "READ fact with no script check" "$V" "has no script check" \
  data/rows/leanvm.json 'pv=d["fields"]["evmVerifier"]["provenance"]; pv["source"]="eth-verifier-costs:rows/table.json"; del pv["quotes"]'
case_run "whitespace-only quote" "$V" "quote shorter than 8 characters" \
  data/rows/noir.json 'd["fields"]["category"]["provenance"]["quotes"][0]["text"]=" "*8'
case_run "licence value its quotes do not support" "$V" "licence id 'GPL-3.0' not supported" \
  data/rows/noir.json 'd["fields"]["license"]["value"]="GPL-3.0"'
case_run "licence id without an evidence rule" "$V" "has no evidence rule" \
  data/rows/gnark.json 'd["fields"]["license"]["value"]="BSD-3-Clause"'
case_run "creator absent from its quotes" "$V" "creator 'Somebody Else' not found" \
  data/rows/halo2.json 'd["fields"]["creator"]["value"]="Somebody Else"'
case_run "impossible check date" "$V" "is not a calendar date" \
  data/rows/zisk.json 'd["fields"]["category"]["provenance"]["checkedOn"]="2026-13-45"'
case_run "future check date" "$V" "checkedOn 2031-01-01 outside" \
  data/rows/zisk.json 'd["fields"]["creator"]["provenance"]["checkedOn"]="2031-01-01"'
case_run "release dated after its check" "$V" "after its check date" \
  data/rows/ziren.json 'd["fields"]["latestRelease"]["provenance"]["checkedOn"]="2026-12-01"'
case_run "missing field" "$V" "missing trustedSetups" \
  data/rows/stwo.json 'del d["fields"]["trustedSetups"]'
case_run "gas cell differs from eth-verifier-costs" "$V" "osaka = 824800, extract has 824799" \
  data/rows/barretenberg.json 'd["fields"]["gas"]["value"][0]["osaka"]+=1'
case_run "gas cell without a key the extract carries" "$V" "lacks glamsterdamTag" \
  data/rows/leanvm.json 'del d["fields"]["gas"]["value"][0]["glamsterdamTag"]'
case_run "gas cell dropped from a stack" "$V" "attached to 0 stacks" \
  data/rows/snarkjs.json 'd["fields"]["gas"]["value"].pop(0)'
case_run "gas row attached and listed as unattached" "$V" "listed as unattached" \
  data/gas/unattached.json 'd["railgun-unshield"]="planted"'
case_run "gas row absent from eth-verifier-costs" "$V" "not in the eth-verifier-costs extract" \
  data/rows/snarkjs.json 'd["fields"]["gas"]["value"][0]["rowId"]="made-up-row"'
case_run "gas cited at another commit" "$V" "gas provenance must be" \
  data/rows/ziren.json 'd["fields"]["gas"]["provenance"]["commit"]="0"*40'
case_run "tag outside the vocabulary" "$V" "Field.Unknown not in schema/vocabulary.json" \
  data/rows/risc0.json 'd["fields"]["techStack"]["value"]["core"].append("Field.Unknown")'
case_run "verdict word" "$V" "verdict word" \
  data/rows/plonky3.json 'd["fields"]["proofSystemInfo"]["value"]+=" KEPT"'
case_run "ranking word" "$V" "ranking or recommendation" \
  data/rows/halo2.json 'd["fields"]["evmVerifier"]["value"]="the best route"'
case_run "superlative and top choice" "$V" "ranking or recommendation" \
  data/rows/jolt.json 'd["fields"]["proofSystemInfo"]["value"]+=", the most efficient and top choice"'
case_run "priority claim" "$V" "priority claim" \
  data/rows/sp1.json 'd["fields"]["proofSystemInfo"]["value"]="The first zkVM"'
case_run "post-quantum secure" "$V" "banned phrase" \
  data/rows/whir.json 'd["fields"]["proofSystemInfo"]["value"]+=", post-quantum secure"'
case_run "security-level claim" "$V" "security-level claim" \
  data/rows/zisk.json 'd["fields"]["proofSystemInfo"]["value"]+=" at 128 bits of security"'
case_run "denylist term (canary)" "$V" "local denylist term" \
  data/rows/leanvm.json 'd["fields"]["proofSystemInfo"]["value"]+=" zzcanaryterm"'
case_run "em dash in a quote" "$V" "quote carries an en or em dash" \
  data/rows/openvm.json 'd["fields"]["category"]["provenance"]["quotes"][0]["text"]+=" \u2014 x"'
case_run "row id differs from file name" "$V" "does not match the file name" \
  data/rows/binius64.json 'd["id"]="binius"'
case_run "gas extract edited" "$V" "extract has 824800" \
  data/gas/eth-verifier-costs.json 'd["rows"]["howl-ultrahonk-withdraw-verify"]["osaka"]+=1'
case_run "README table edited by hand" "python3 scripts/catalog.py render --check" "stale .*README.md" \
  README.md 'sed:s/| \[Noir\]/| [Noir!]/'
case_run "lab label without an ownWork citation" "$V" "without an ownWork citation" \
  data/gas/eth-verifier-costs.json 'del d["rows"]["groth16-bls12-381-deposit"]["ownWork"]'
case_run "ownWork citation without a commit" "$V" "ownWork lacks a 40-hex commit" \
  data/gas/eth-verifier-costs.json 'del d["rows"]["howl-whir-staged-transfer"]["ownWork"]["commit"]'
case_run "own-work.json and the extract disagree" "$V" "differ from data/gas/own-work.json" \
  data/gas/own-work.json 'd["rows"]["howl-whir-staged-withdraw"]["commit"]="0"*40'
case_run "ranking word in own-work.json" "$V" "own-work.json.*ranking or recommendation" \
  data/gas/own-work.json 'd["rows"]["howl-ultrahonk-withdraw-verify"]["status"]+=", the fastest route"'
if [ -n "$GAS_CHECKOUT" ]; then
  G="python3 scripts/catalog.py verify-gas $GAS_CHECKOUT"
  case_run "extract and row edited together" "$G" "row howl-ultrahonk-withdraw-verify differs" \
    data/gas/eth-verifier-costs.json 'd["rows"]["howl-ultrahonk-withdraw-verify"]["osaka"]+=1' \
    data/rows/barretenberg.json 'd["fields"]["gas"]["value"][0]["osaka"]+=1'
  case_run "extract blob id edited" "$G" "extract records" \
    data/gas/eth-verifier-costs.json 'd["gitBlob"]="0"*40'
  case_run "extract cited at a commit the dataset lacks" "$G" "absent from the checkout" \
    data/gas/eth-verifier-costs.json 'd["commit"]="0"*40'
  case_run "own-work text changed without re-extraction" "$G" "row howl-ultrahonk-transfer differs" \
    data/gas/own-work.json 'd["rows"]["howl-ultrahonk-transfer"]["status"]="changed"'
  case_run "own-work names a row the dataset lacks" "$G" "names made-up-row, absent from rows/table.json" \
    data/gas/own-work.json 'd["rows"]["made-up-row"]=dict(d["rows"]["howl-ultrahonk-transfer"])'
  case_run "dataset row naming Howl without an own-work entry" "$G" "add it to data/gas/own-work.json" \
    data/gas/own-work.json 'del d["rows"]["howl-ultrahonk-withdraw"]'
  python3 scripts/catalog.py validate >/dev/null 2>&1 || echo "note: validate is red on the clean tree"
fi
if [ $NETWORK = 1 ]; then
  S="python3 scripts/catalog.py verify-sources"
  case_run "quote absent from the source" "$S" '"field": "category", "check": "quote"' \
    data/rows/provekit.json 'd["fields"]["category"]["provenance"]["quotes"][0]["text"]="ProveKit compiles Circom programs"'
  case_run "whitespace-only quote (source check)" "$S" '"field": "category", "check": "quote"' \
    data/rows/noir.json 'd["fields"]["category"]["provenance"]["quotes"][0]["text"]=" "*8'
  case_run "quote read at a commit that does not exist" "$S" '"field": "creator", "check": "quote"' \
    data/rows/noir.json 'd["fields"]["creator"]["provenance"]["commit"]="0"*40'
  case_run "repository commit that does not exist" "$S" '"field": "repository", "check": "commit readable"' \
    data/rows/halo2.json 'd["fields"]["repository"]["provenance"]["commit"]="0"*40'
  case_run "release tag on a wrong commit" "$S" '"field": "latestRelease", "check": "tag commit and date"' \
    data/rows/sp1.json 'd["fields"]["latestRelease"]["provenance"]["commit"]=d["fields"]["repository"]["provenance"]["commit"]'
  case_run "release date wrong" "$S" '"field": "latestRelease", "check": "tag commit and date"' \
    data/rows/cairo.json 'd["fields"]["latestRelease"]["value"]["publishedAt"]="2026-01-01"'
fi
echo "plant-check: $pass ok, $fail wrong"
[ $fail = 0 ]
