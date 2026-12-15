# zk-stack-catalog

A machine-readable catalog of 20 zero-knowledge proving stacks (circuit languages, proving backends, commitment
libraries and zkVMs). Every fact carries its provenance: a tag (MEASURED, READ or INFERRED), a source URL, the commit
or block it was read at and the check date. Field names follow the ETHBEAT ZK Catalog where one exists. The verifier
gas column comes from [hisoka-io/eth-verifier-costs](https://github.com/hisoka-io/eth-verifier-costs) at commit
`6934ccb`.

**Headline:** on 2026-12-14, 220 of 220 facts carry provenance, 172 of 172 READ facts have a script check and 292 of
292 source checks pass. The script checks are a quote re-read from the source at its commit (113), the release API
(20), a read of the repository at the pinned commit (19) and equality with the gas extract (20). Licence and creator
values are checked against their quotes; the other values are read by hand against the quotes printed beside them in
[CATALOG.md](CATALOG.md). Scope: the catalog records each stack as its own sources and ETHBEAT state it; security
parameters stay with each stack's own documentation.

**Status:** experimental dataset, 20 rows checked on 2026-12-14. Audit and formal verification links per stack are a
next milestone (RESULTS.md section 6).

## Run it

```sh
python3 scripts/catalog.py validate          # offline: schema, provenance, value-to-quote binding, gas cells, wording
python3 scripts/catalog.py verify-sources    # network: re-reads every quote, repository commit, release tag and date
bash tests/plant-check.sh                    # shows each offline check can fail (add --network, --gas <checkout>)
```

Python 3.9 or later, standard library only (run on 3.9.25, 3.12.3 and 3.15.2). `verify-sources` and `linkcheck` read
GitHub; they use the `gh` CLI when it is installed and anonymous HTTPS otherwise. Anonymous access allows 60 API
requests per hour per IP and a full run uses 41, so a second anonymous run within the hour can reach the limit; the
run then stops with a message naming the reset time, and the response cache lets a re-run resume. Details in
[REPRODUCE.md](REPRODUCE.md).

## Headline numbers

| What | Value | Tag |
|---|---|---|
| Rows | 20 stacks, 11 facts each, 220 facts | MEASURED (`validate`) |
| Facts with provenance (tag, source, commit or block, valid check date) | 220 of 220 | MEASURED (`validate`) |
| READ facts with a script check (quote, release API, repository read, gas cell) | 172 of 172 | MEASURED (`stats`) |
| Licence values supported by their quotes; READ creator values found in their quotes | 20 of 20; 17 of 17 | MEASURED (`validate`) |
| Source checks passing: quotes, repository commits, release tags and dates | 292 of 292 (252 quotes) | MEASURED (`verify-sources`) |
| URLs in the data answering HTTP 200 | 121 of 121 | MEASURED (`linkcheck`) |
| Rows cross-linked to an ETHBEAT ZK Catalog project | 6 of 20 | READ (l2beat/l2beat at `882089cd`) |
| eth-verifier-costs rows attached to a stack, cell for cell; the other 3 listed with a reason | 14 of 17 | MEASURED (`validate`) |
| eth-verifier-costs rows measuring Howl or its two companion labs, each with repository, commit and status | 8 of 17 | MEASURED (`stats`) |
| Gas extract re-derived from eth-verifier-costs at commit `6934ccb` (blob re-hashed) | byte for byte | MEASURED (`verify-gas`) |
| Checks shown able to fail (plant, red with the expected line, restore by sha256, green) | 38 offline, 6 gas, 6 network cases | MEASURED (`tests/plant-check.sh`) |

Full results with commands and logs: [RESULTS.md](RESULTS.md). Every field of every row, with its source and quotes:
[CATALOG.md](CATALOG.md).

## The catalog

Rendered from `data/rows/*.json` by `python3 scripts/catalog.py render`. Gas cells: eth-verifier-costs
[`rows/table.json`](https://github.com/hisoka-io/eth-verifier-costs/blob/6934ccb1596fd52f603a9ae1f451fbebe238db45/rows/table.json)
at commit `6934ccb`. Osaka is mainnet's rule set on 2026-12-13, when eth-verifier-costs measured; Glamsterdam rules
apply on Hoodi from 2026-12-15 19:12:24 UTC (EIP-7773). The Glamsterdam column holds the dataset's `glamsterdam`
field (Sepolia, where Glamsterdam has been live since 2026-10-06, or the derivation the cell's tag names); the
dataset's `glamsterdamHoodi` field stays in the dataset. Each cell keeps the dataset's own tags; each row's scope
text is in `data/gas/eth-verifier-costs.json`. Rows that measure Howl or its two companion labs sit in the own-work
table under the stack table, each with what it measures and the commit of the measured code.

<!-- catalog:start -->
| Stack | Category | Creator | Proof system | Field or curve | PCS | ISA | Final wrap | Trusted setups | Licence | Latest release | ETHBEAT | Verifier gas (eth-verifier-costs) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| [ZKsync Airbender](https://github.com/matter-labs/zksync-airbender) | zkvm | Matter Labs | Airbender | Mersenne31 | FRI | RISC-V 32bit | FFLONK (Zksync), BN254 | Aztec Ignition | MIT OR Apache-2.0 | v0.5.2 (2025-12-19) | [airbender](https://ethbeat.org/zk-catalog/airbender) | zksync-airbender-v3: 5,330,077 (Osaka), 7,008,152 (Glamsterdam), READ; Glamsterdam DERIVED (execution held) |
| [arkworks ark-groth16](https://github.com/arkworks-rs/groth16) | library | arkworks | Groth16 (Arkworks) | - | - | - | - | Circuit-specific setup (Groth16) | MIT OR Apache-2.0 | v0.3.0 (2021-06-06) | - | groth16-bls12-381-withdraw: in the own-work table<br>groth16-bls12-381-deposit: in the own-work table |
| [Barretenberg (bb)](https://github.com/AztecProtocol/aztec-packages) | backend | Aztec | PLONK (UltraHonk) | BN254, Grumpkin | KZG, IPA | - | - | Aztec Ignition | Apache-2.0 | v6.1.0 (2026-11-19) | [barretenberg](https://ethbeat.org/zk-catalog/barretenberg) | howl-ultrahonk-withdraw-verify: in the own-work table<br>howl-ultrahonk-transfer-verify: in the own-work table |
| [Binius64](https://github.com/binius-zk/binius64) | library | The Binius Developers; Irreducible, Inc. | Binius64 | Binary field (64-bit words) | - | - | - | none listed | MIT OR Apache-2.0 | none published | - | no row at this commit |
| [Cairo](https://github.com/starkware-libs/cairo) | dsl | Starkware | - | - | - | Sierra, Cairo ASM | - | none listed | Apache-2.0 | v2.22.0 (2026-11-25) | - | no row at this commit |
| [gnark](https://github.com/Consensys-Incorporated/gnark) | library | Consensys | Groth16 (Gnark), PLONK (Gnark) | BN254, BLS12-381, BLS12-377, BW6-761 | - | - | - | Circuit-specific setup (Groth16) | Apache-2.0 | v0.16.5 (2026-11-09) | - | no row at this commit |
| [halo2 (zcash)](https://github.com/zcash/halo2) | library | Electric Coin Company | PLONK (Halo2) | Pallas, Vesta | IPA | - | - | none listed | MIT OR Apache-2.0 | none published | - | no row at this commit |
| [Jolt](https://github.com/a16z/jolt) | zkvm | a16z | Lookup-based SNARK (Jolt) | - | - | RISC-V 64bit | - | none listed | MIT OR Apache-2.0 | none published | - | no row at this commit |
| [leanVM](https://github.com/leanEthereum/leanVM) | zkvm | leanEthereum | leanVM | 192-bit binary tower field | WHIR | - | - | none listed | MIT OR Apache-2.0 | bindings-v0.23.0 (2026-12-11) | - | sol-whir-p3-leanvm-terminal: 10,666,368 (Osaka), 10,660,368 (Glamsterdam), READ; Glamsterdam DERIVED (execution held)<br>zkleanvm-terminal: ~8.0M (Osaka), - (Glamsterdam), READ |
| [Noir](https://github.com/noir-lang/noir) | dsl | Aztec Foundation | - | - | - | - | - | none listed | MIT OR Apache-2.0 | v1.0.0 (2026-10-29) | - | no row at this commit |
| [OpenVM](https://github.com/openvm-org/openvm) | zkvm | Axiom | OpenVM SWIRL, Plonky3 | Baby Bear | WHIR | RISC-V 32bit | PLONK (Halo2), BN254, KZG | Halo2 KZG over BN254 | MIT OR Apache-2.0 | v2.1.0 (2026-11-04) | [openvmprover](https://ethbeat.org/zk-catalog/openvmprover) | no row at this commit |
| [Plonky3](https://github.com/Plonky3/Plonky3) | library | The Plonky3 Authors | Plonky3 | Mersenne31, Baby Bear, Koala Bear, Goldilocks | FRI, WHIR | - | - | none listed | MIT OR Apache-2.0 | p3-word-backend-v0.9.0-rc.2 (2026-10-16) | - | no row at this commit |
| [ProveKit](https://github.com/worldfnd/provekit) | backend | World Foundation | Spartan | - | WHIR | - | Groth16 (Gnark) | none listed | MIT | v1.0.3 (2026-10-27) | - | howl-whir-staged-transfer: in the own-work table<br>howl-whir-staged-withdraw: in the own-work table |
| [RISC Zero zkVM](https://github.com/risc0/risc0) | zkvm | RISC Zero | Risc0 | Baby Bear | - | RISC-V 32bit | Groth16 (Risc0 v3.1.0), BN254 | Risc0 v3.1.0 Groth16 | Apache-2.0 | v3.1.0 (2026-11-10) | [risc0](https://ethbeat.org/zk-catalog/risc0) | no row at this commit |
| [snarkjs (with circom)](https://github.com/iden3/snarkjs) | library | iden3 | Groth16 (Snarkjs), PLONK, FFLONK (Snarkjs) | BN254, BLS12-381 | - | - | - | Powers of tau (phase 1) and a circuit-specific phase 2 | GPL-3.0 | v0.7.6 (2026-01-26) | - | tornado-withdraw-1eth: 349,043 to 349,079 (Osaka), 343,043 to 343,079 (Glamsterdam), MEASURED; Glamsterdam DERIVED (execution held)<br>privacy-pools-withdraw: 611,379 to 716,386 (Osaka), 605,379 to 710,386 (Glamsterdam), MEASURED; Glamsterdam DERIVED (execution held)<br>railgun-unshield: 1,132,300 (Osaka), 1,126,300 (Glamsterdam), MEASURED; Glamsterdam DERIVED (execution held) |
| [SP1](https://github.com/succinctlabs/sp1) | zkvm | Succinct | Plonky3 | Koala Bear | - | RISC-V 64bit | Groth16 (SP1 v6.1.0), PLONK (Gnark), BN254 | Aztec Ignition; SP1 Hypercube v6.1.0 Groth16 circuit-specific setup | MIT OR Apache-2.0 | v6.10.0 (2026-10-23) | [sp1hypercube](https://ethbeat.org/zk-catalog/sp1hypercube) | no row at this commit |
| [Stwo](https://github.com/starkware-libs/stwo) | library | Starkware | Stwo | Mersenne31 | - | - | - | Transparent setup | Apache-2.0 | v1.0.0 (2025-07-18) | [stwo](https://ethbeat.org/zk-catalog/stwo) | no row at this commit |
| [WHIR](https://github.com/worldfnd/whir) | library | Gal Arnon, Alessandro Chiesa, Giacomo Fenzi, Eylon Yogev | - | Goldilocks | WHIR | - | - | none listed | MIT OR Apache-2.0 | provekit-whir-v0.2.0 (2026-09-08) | - | no row at this commit |
| [Ziren](https://github.com/ProjectZKM/Ziren) | zkvm | ZKM | Ziren, Plonky3 | Koala Bear | - | MIPS32r2 | Groth16, PLONK, BN254 | none listed | MIT OR Apache-2.0 | v2.1.0 (2026-12-10) | - | tacit-starfish-mainnet: 20,459,200 to 20,492,390 (Osaka), 23,066,517 to 23,138,758 (Glamsterdam), MEASURED; Glamsterdam DERIVED (execution held)<br>tacit-starfish: 20.5M to 20.7M (Osaka), - (Glamsterdam), READ |
| [ZisK](https://github.com/0xPolygonHermez/zisk) | zkvm | Polygon | ZisK | - | - | RISC-V 64bit | - | none listed | MIT OR Apache-2.0 | v1.4.0-alpha (2026-10-29) | - | no row at this commit |

Own-work rows: eth-verifier-costs rows that measure Howl or its two companion labs, each with what it measures and the commit of the measured code (`data/gas/own-work.json`). noir-groth16-bls12-381 and the howl-whir-evm folder of howl-research are public at the cited commits.

| Row | Stack row | Project | System | What is measured | Osaka | Glamsterdam | Tag | Source of the measured code | Status |
|---|---|---|---|---|---|---|---|---|---|
| groth16-bls12-381-deposit | arkworks ark-groth16 | Howl deposit statement ported to Groth16 (noir-groth16-bls12-381 lab) | Groth16 over BLS12-381 via EIP-2537 (single-party setup from OS randomness: measurement only) | verify() of one deposit proof, called directly (verifier only, 274,500 execution) | 308,156 | 302,156 | MEASURED | [hisoka-io/noir-groth16-bls12-381](https://github.com/hisoka-io/noir-groth16-bls12-381/tree/acee1e77ba37ffa7e26e27d06a882894ace4e2a6) at `acee1e77` | public repository; the measured verifier sources and proofs come from an earlier build of its generator (eth-verifier-costs https://github.com/hisoka-io/eth-verifier-costs/blob/6934ccb1596fd52f603a9ae1f451fbebe238db45/RESULTS.md section 3); the lab at the cited commit reports 320,097 (withdraw) and 274,392 (deposit) execution for the rebuilt port (README.md lines 36 and 37) |
| groth16-bls12-381-withdraw | arkworks ark-groth16 | Howl withdraw statement ported to Groth16 (noir-groth16-bls12-381 lab) | Groth16 over BLS12-381 via EIP-2537 (single-party setup from OS randomness: measurement only) | verify() of one withdraw proof, called directly (verifier only, 320,205 execution) | 355,481 | 349,481 | MEASURED | [hisoka-io/noir-groth16-bls12-381](https://github.com/hisoka-io/noir-groth16-bls12-381/tree/acee1e77ba37ffa7e26e27d06a882894ace4e2a6) at `acee1e77` | public repository; the measured verifier sources and proofs come from an earlier build of its generator (eth-verifier-costs https://github.com/hisoka-io/eth-verifier-costs/blob/6934ccb1596fd52f603a9ae1f451fbebe238db45/RESULTS.md section 3); the lab at the cited commit reports 320,097 (withdraw) and 274,392 (deposit) execution for the rebuilt port (README.md lines 36 and 37) |
| howl-ultrahonk-transfer | - | Howl (hisoka-io/darkpool) | UltraHonk ZK over BN254 (bb 5.3.0, optimized verifier) | one transfer transaction on a warm pool, whole transaction including pool logic | 962,035 | 1,067,655 | MEASURED | [hisoka-io/darkpool](https://github.com/hisoka-io/darkpool/tree/b17ae056530b723506a46d52517793712488f491) at `b17ae056` | public repository |
| howl-ultrahonk-transfer-verify | Barretenberg (bb) | Howl (hisoka-io/darkpool) | UltraHonk ZK over BN254 (bb 5.3.0, optimized verifier) | verify() of one transfer proof, called directly (verifier only, 674,719 execution) | 831,199 | 825,199 | MEASURED | [hisoka-io/darkpool](https://github.com/hisoka-io/darkpool/tree/b17ae056530b723506a46d52517793712488f491) at `b17ae056` | public repository |
| howl-ultrahonk-withdraw | - | Howl (hisoka-io/darkpool) | UltraHonk ZK over BN254 (bb 5.3.0, optimized verifier) | one withdraw transaction on a warm pool, whole transaction including pool logic | 1,003,007 | 1,205,031 | MEASURED | [hisoka-io/darkpool](https://github.com/hisoka-io/darkpool/tree/b17ae056530b723506a46d52517793712488f491) at `b17ae056` | public repository |
| howl-ultrahonk-withdraw-verify | Barretenberg (bb) | Howl (hisoka-io/darkpool) | UltraHonk ZK over BN254 (bb 5.3.0, optimized verifier) | verify() of one withdraw proof, called directly (verifier only, 673,039 execution) | 824,799 | 818,799 | MEASURED | [hisoka-io/darkpool](https://github.com/hisoka-io/darkpool/tree/b17ae056530b723506a46d52517793712488f491) at `b17ae056` | public repository |
| howl-whir-staged-transfer | ProveKit | Howl transfer statement as Spartan + WHIR (howl-whir-evm lab) | Spartan + WHIR over the BN254 scalar field (ProveKit, Keccak transcript), staged verify-and-record, no recursion | verify of one transfer proof: the proof transaction, 2 stage transactions and a final verify() call that reads the record (verifier only; one-time creates and the matrix data contracts excluded) | 39,419,946 | 39,743,760 | MEASURED | [hisoka-io/howl-research](https://github.com/hisoka-io/howl-research/tree/f4122d2d7a7af3e5b0eb4f204768ccb4ebc98445) at `f4122d2d` | public repository, folder howl-whir-evm/; the measured flow comes from the proofs and contracts of an earlier build of its verifier (eth-verifier-costs https://github.com/hisoka-io/eth-verifier-costs/blob/6934ccb1596fd52f603a9ae1f451fbebe238db45/RESULTS.md section 3); the folder at the cited commit reports 39,705,413 gas on Sepolia (Glamsterdam rules) and 39,381,599 under mainnet rules (Osaka) for 3 transactions plus the final verify() call (https://github.com/hisoka-io/howl-research/blob/f4122d2d7a7af3e5b0eb4f204768ccb4ebc98445/howl-whir-evm/RESULTS.md lines 61 and 92) |
| howl-whir-staged-withdraw | ProveKit | Howl withdraw statement as Spartan + WHIR (howl-whir-evm lab) | Spartan + WHIR over the BN254 scalar field (ProveKit, Keccak transcript), staged verify-and-record, no recursion | verify of one withdraw proof: the proof transaction, 3 stage transactions and a final verify() call that reads the record (verifier only; one-time creates and the matrix data contracts excluded) | 50,144,895 | 50,474,025 | MEASURED | [hisoka-io/howl-research](https://github.com/hisoka-io/howl-research/tree/f4122d2d7a7af3e5b0eb4f204768ccb4ebc98445) at `f4122d2d` | public repository, folder howl-whir-evm/; the measured flow comes from the proofs and contracts of an earlier build of its verifier (eth-verifier-costs https://github.com/hisoka-io/eth-verifier-costs/blob/6934ccb1596fd52f603a9ae1f451fbebe238db45/RESULTS.md section 3); the folder at the cited commit reports 50,464,775 gas on Sepolia (Glamsterdam rules) and 50,135,645 under mainnet rules (Osaka) for 4 transactions plus the final verify() call, and 50.5M to 52.3M on Sepolia over the proofs it measured (https://github.com/hisoka-io/howl-research/blob/f4122d2d7a7af3e5b0eb4f204768ccb4ebc98445/howl-whir-evm/RESULTS.md lines 62, 82 and 93) |
<!-- catalog:end -->

## Data model

- `schema/row.schema.json`: JSON Schema (draft 2020-12) for one row. Every fact is `{value, provenance}`;
  provenance needs `tag`, `source`, `checkedOn` (a real date, not after the run) and a `commit` or a `block`; READ
  facts carry quotes unless a script checks them another way; INFERRED facts carry their reasoning; a MEASURED fact
  names its command and log in `measuredBy`.
- `schema/vocabulary.json`: tag vocabulary. Keys and names copy the ETHBEAT ZK Catalog tags (`STARK.Plonky3`,
  `curve.BN254`, `PCS.KZG` and so on) where they exist; 21 tags are added in the same style.
- Field names from ETHBEAT's `ProjectZkCatalogInfo`: `creator`, `techStack` (with `finalWrap`), `proofSystemInfo`,
  `trustedSetups` (its `id`, `name` and `shortDescription`). Added here: `category`, `repository`, `license`,
  `latestRelease`, `evmVerifier`, `ethbeatProject`, `gas`.
- `data/gas/eth-verifier-costs.json`: the gas rows extracted from eth-verifier-costs by `scripts/extract_gas.py`,
  with the source commit and the git blob id of the file read. `data/gas/unattached.json` names the dataset rows
  that belong to no stack here, each with its reason; `validate` requires every other row to sit on exactly one
  stack. `scripts/catalog.py verify-gas <checkout>` re-derives the extract from an eth-verifier-costs checkout.
- `data/gas/own-work.json`: for the 8 dataset rows that measure Howl or its two companion labs, the project text, the
  repository and commit of the measured code, and its status (a public repository; where a row's measured flow comes
  from an earlier build, the status says so and gives the figures the cited commit reports). `extract_gas.py` applies
  it and stops on a dataset row that names Howl, Hisoka or a lab without an entry; `validate` requires the extract
  and this file to agree.
- `data/snapshots/github.json`: default-branch heads and latest releases from the GitHub API on the check date.

## Builds on

- ETHBEAT ZK Catalog (formerly L2BEAT), [l2beat/l2beat](https://github.com/l2beat/l2beat), MIT: field names, tag
  vocabulary, trusted-setup names, and six project cross-links.
- eth-verifier-costs, a companion dataset of verifier gas under Osaka and Glamsterdam rules,
  [hisoka-io/eth-verifier-costs](https://github.com/hisoka-io/eth-verifier-costs) at `6934ccb`, MIT OR Apache-2.0:
  every gas cell.
- Measured code of the own-work rows: Howl at [hisoka-io/darkpool](https://github.com/hisoka-io/darkpool) `b17ae056`,
  the companion lab [hisoka-io/noir-groth16-bls12-381](https://github.com/hisoka-io/noir-groth16-bls12-381/tree/acee1e77ba37ffa7e26e27d06a882894ace4e2a6) `acee1e77`, and the companion lab
  howl-whir-evm, the folder [`howl-whir-evm/`](https://github.com/hisoka-io/howl-research/tree/f4122d2d7a7af3e5b0eb4f204768ccb4ebc98445/howl-whir-evm) of
  [hisoka-io/howl-research](https://github.com/hisoka-io/howl-research) at `f4122d2d`.
- Each stack's own repository, cited per fact in [CATALOG.md](CATALOG.md); see [SOURCES.md](SOURCES.md).

## Licence

MIT OR Apache-2.0 (see [LICENSE](LICENSE)). Quotes are short citations of the listed upstream files; see
[NOTICE](NOTICE).
