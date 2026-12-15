# SOURCES

Every source read for this dataset, with its licence and what was taken. Per-fact citations (path, commit, quote) are in `data/rows/*.json` and [CATALOG.md](CATALOG.md).

## Reused with credit

| Source | Licence | Reused |
|---|---|---|
| [l2beat/l2beat](https://github.com/l2beat/l2beat) at `882089cd21ff9bc915712572293af67a716cacbf` (ETHBEAT ZK Catalog data: `packages/config/src/types.ts`, `common/zkCatalogTags.ts`, `common/zkCatalogTrustedSetups.ts`, `projects/*`; guide `packages/config/ZK_CATALOG.md`) | MIT | field names, tag vocabulary, trusted-setup ids and names, six project cross-links, short quotes; see NOTICE |
| eth-verifier-costs (companion dataset), [hisoka-io/eth-verifier-costs](https://github.com/hisoka-io/eth-verifier-costs) at `6934ccb1596fd52f603a9ae1f451fbebe238db45` ([`rows/table.json`](https://github.com/hisoka-io/eth-verifier-costs/blob/6934ccb1596fd52f603a9ae1f451fbebe238db45/rows/table.json)) | MIT OR Apache-2.0 | 17 verifier gas rows, 14 attached to stacks; project text of 8 rows from `data/gas/own-work.json` |

## Measured code of the own-work gas rows (cited, nothing copied)

| Source | Commit | Status | Rows |
|---|---|---|---|
| Howl, [hisoka-io/darkpool](https://github.com/hisoka-io/darkpool) | `b17ae056530b723506a46d52517793712488f491` | public | howl-ultrahonk-withdraw, howl-ultrahonk-transfer and their -verify rows |
| noir-groth16-bls12-381 (lab), [hisoka-io/noir-groth16-bls12-381](https://github.com/hisoka-io/noir-groth16-bls12-381) | `acee1e77ba37ffa7e26e27d06a882894ace4e2a6` | public | groth16-bls12-381-withdraw, groth16-bls12-381-deposit |
| howl-whir-evm (lab), folder `howl-whir-evm/` of [hisoka-io/howl-research](https://github.com/hisoka-io/howl-research) | `f4122d2d7a7af3e5b0eb4f204768ccb4ebc98445` | public | howl-whir-staged-transfer, howl-whir-staged-withdraw |

## Read and quoted (one row each; quotes are citations, no code copied)

| Row | Repository | Commit read | Licence (as recorded in the row) |
|---|---|---|---|
| airbender | [matter-labs/zksync-airbender](https://github.com/matter-labs/zksync-airbender) | `0decdcdb515e3db01178bf20aac20c18ea6168e2` | MIT OR Apache-2.0 (READ) |
| arkworks-groth16 | [arkworks-rs/groth16](https://github.com/arkworks-rs/groth16) | `8f0904a7d7a2c8945bf770bdd3c2081e0be1941a` | MIT OR Apache-2.0 (READ) |
| barretenberg | [AztecProtocol/aztec-packages](https://github.com/AztecProtocol/aztec-packages) | `10ed5e21d8871df437975aa34424c6ca71a7ec2c` | Apache-2.0 (READ) |
| binius64 | [binius-zk/binius64](https://github.com/binius-zk/binius64) | `487127b4af96f5d0c0bf2c960fcd0c706ef13b11` | MIT OR Apache-2.0 (READ) |
| cairo | [starkware-libs/cairo](https://github.com/starkware-libs/cairo) | `5972a12ede7ef3e197da187f10c5ff20ca47278b` | Apache-2.0 (READ) |
| gnark | [Consensys-Incorporated/gnark](https://github.com/Consensys-Incorporated/gnark) | `6ed008a4d979a49cb030de8a16e3e484553fb36f` | Apache-2.0 (READ) |
| halo2 | [zcash/halo2](https://github.com/zcash/halo2) | `46c051557b36e58053d1b7f28d533dfb1eec3262` | MIT OR Apache-2.0 (READ) |
| jolt | [a16z/jolt](https://github.com/a16z/jolt) | `1e49987494d398dc2b340bb912dec379bc7d6e6d` | MIT OR Apache-2.0 (READ) |
| leanvm | [leanEthereum/leanVM](https://github.com/leanEthereum/leanVM) | `59d879e6acdcfd9c000f0a36a2bf18e453482fb4` | MIT OR Apache-2.0 (INFERRED) |
| noir | [noir-lang/noir](https://github.com/noir-lang/noir) | `bb64d0a177238b6fba0ad40a2ea94adc126164f7` | MIT OR Apache-2.0 (READ) |
| openvm | [openvm-org/openvm](https://github.com/openvm-org/openvm) | `df4e8c5cce33b31e103be78856a6cc66ed08e410` | MIT OR Apache-2.0 (INFERRED) |
| plonky3 | [Plonky3/Plonky3](https://github.com/Plonky3/Plonky3) | `0d803737b681774186cd283b1fd2d8e493655c82` | MIT OR Apache-2.0 (INFERRED) |
| provekit | [worldfnd/provekit](https://github.com/worldfnd/provekit) | `5ecf4c7987b35b33e9abd0f807b8e31804bbbc8f` | MIT (READ) |
| risc0 | [risc0/risc0](https://github.com/risc0/risc0) | `6b4b78dca096e7689b38faebec56f19c48afdf29` | Apache-2.0 (READ) |
| snarkjs | [iden3/snarkjs](https://github.com/iden3/snarkjs) | `f4f9035fdc5468148c67a88b0cc7ae5517d60fca` | GPL-3.0 (READ) |
| sp1 | [succinctlabs/sp1](https://github.com/succinctlabs/sp1) | `2a6e3f3bf48423192a1dd5facfbbae7acec2a151` | MIT OR Apache-2.0 (INFERRED) |
| stwo | [starkware-libs/stwo](https://github.com/starkware-libs/stwo) | `d5a6afa9be3bea86032156401d37c079ddd3204d` | Apache-2.0 (READ) |
| whir | [worldfnd/whir](https://github.com/worldfnd/whir) | `ab4f564c56f52dea72c2afbebbab0853cd20a85f` | MIT OR Apache-2.0 (INFERRED) |
| ziren | [ProjectZKM/Ziren](https://github.com/ProjectZKM/Ziren) | `7d69506d931dd64bfa534d32cc3346c7c39ec21d` | MIT OR Apache-2.0 (INFERRED) |
| zisk | [0xPolygonHermez/zisk](https://github.com/0xPolygonHermez/zisk) | `177ba88fd2d3ee96f52b21cef0047080515dc30b` | MIT OR Apache-2.0 (READ) |

Also read for single facts: `AztecProtocol/aztec-packages` `barretenberg/docs/docs/index.md` and `barretenberg/trusted_setup.md` (Noir and Barretenberg rows); `succinctlabs/sp1` `crates/prover/CIRCUITS.md`, `crates/verifier/README.md`, `slop/crates/koala-bear/README.md`; `risc0/risc0` `risc0/core/src/field/baby_bear.rs`; `matter-labs/zksync-airbender` `docs/philosophy_and_logic.md`; `openvm-org/openvm` `docs/crates/recursion/README.md`; `0xPolygonHermez/zisk` `book/introduction.md`, `book/developer/intro.md`; `ProjectZKM/Ziren` `docs/src/introduction/overview.md`, `docs/src/design/stark.md`; `zcash/halo2` `halo2_proofs/README.md`. All at the commits in the rows.

Quoted for the leanVM `evmVerifier` fact, at the commits the eth-verifier-costs gas rows cite: `ethereum/sol-whir-p3` `README.md` at `b82359ec98e1e3c9f6f39ebf984e7aefb0eeb9be` and `zerc20io/zkLeanVM` `README.md` at `e03a00000bc436a902957b3f5593aba115e871fb` (short citations; no code copied). Quoted for the halo2 proof-system fact: `zcash/halo2` `halo2_proofs/Cargo.toml` at the row commit.

## Neighbouring trackers (read only, nothing copied)

| Tracker | Licence | Relation |
|---|---|---|
| [ETHBEAT ZK Catalog](https://ethbeat.org/zk-catalog) | MIT (data in l2beat/l2beat) | Deployed proving systems, verifier hashes, trusted setups; this catalog reuses its field names and links its project pages |
| [Ethproofs CSP benchmarks](https://github.com/ethereum/csp-benchmarks) | no licence file found | Client-side prover benchmarks; cited, nothing copied |
| [ethproofs/ethproofs](https://github.com/ethproofs/ethproofs) | Apache-2.0 | Real-time zkVM proving; complementary |
| [ethereum/soundcalc](https://github.com/ethereum/soundcalc) | Apache-2.0 | Soundness calculator for hash-based systems; complementary |
| [ethereum/pq-chain-analysis](https://github.com/ethereum/pq-chain-analysis) | CC0-1.0 | Census of cryptography used by mainnet contracts; complementary |
| [ethsystems/map](https://github.com/ethsystems/map) | CC0-1.0 | Qualitative privacy patterns, including a proof-system table |
| [ZKNoxHQ/PQbeat](https://github.com/ZKNoxHQ/PQbeat) | no licence file found | Readiness stages for chains, wallets and protocols; read only |
| [zksecurity/zkbugs](https://github.com/zksecurity/zkbugs) | MIT | Reproduced circuit and backend bugs; a per-stack link is a next milestone |
| [noir-lang/awesome-noir](https://github.com/noir-lang/awesome-noir) | CC0-1.0 | Noir backends and tools list |
| [arXiv 2502.07063](https://arxiv.org/abs/2502.07063) | arXiv licence | Survey of ZK frameworks |

