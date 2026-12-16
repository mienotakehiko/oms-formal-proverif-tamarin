# OMS formal verification

Author: Takehiko Mieno, Business Development Division, EPSON AVASYS Corporation, Nagano, Japan

This repository collects OMS symbolic models, reproduction helpers and saved experimental evidence. It separates recorded outcomes from new executions; offline checks do not establish a new proof or implementation result. The public repository is https://github.com/mienotakehiko/oms-formal-proverif-tamarin.

The repository accompanies the book chapter "A Formal Analysis of OpenSSF Model Signing for the AI Model Supply Chain". Readers of the chapter start with [`chapter-supplement/README.md`](chapter-supplement/README.md), which holds Supplement S1 to S8 and a claim index.

## Contents

| Path | Purpose |
| --- | --- |
| `LICENSE`, `CITATION.cff` | MIT License for the material of the author, and citation metadata with the affiliation |
| `chapter-supplement/` | Supplement S1 to S8 for the book chapter, chapter claim index, verdict table, one figure and the two supplementary local checks of 16 December 2026 |
| `direct-proof/` | Hash-pinned linked/succ inputs, seven saved attempts and proof audits |
| `sources/` | Read-only, version-fixed source/evidence snapshots, including baseline models and run records |
| `evidence/` | Received author replay, supplement and E4 source/provenance evidence |
| `run.py`, `direct_runner.py`, `scripts/` | Opt-in formal replay and offline consistency helpers |
| `adapters/`, `fixtures/` | Deployment adapter and synthetic public test material; no signing keys |
| Root CSV indexes | Claims, models, queries, recorded invocations and implementation observations |
| `provenance/` | Copy/selection ledgers, fixture decisions and [publication notes](provenance/PUBLICATION-NOTES.md) |
| `qa/`, `archive-evidence/`, `historical-not-authoritative/` | Saved validation and historical records, not current execution instructions |

The tree excludes manuscript TeX/PDF, manuscript figures, tool binaries, environments and private authentication fixtures; `chapter-supplement/` carries the one supplementary figure that the chapter cites. Preserve `sources/` and `evidence/` unchanged: their comments, quotations, tool output and third-party notices belong to fixed evidence, not the current editorial voice. Archived author-written README files and internal working documents likewise retain historical wording; they are not maintained guidance. Historical manifests and ledgers describe their original scope, not necessarily this tree. Only the root `inventory.json` and `SHA256SUMS` describe the current contents; both exclude themselves and each other.

## Fixed versions

The retained records identify OMS v1.0 at `a0c91e2c930298efb8e8445bf475e4fa217d89cd`, ProVerif 2.05, Tamarin 1.12.0 and Maude 3.5.1. Implementation fixtures use model-signing 1.1.1 (tag commit `49285522a7dfe1ae6ae51f9db2b183029727325a`), Sigstore 4.0.0 and Tokenizers 0.22.1. E4c/E4d additionally require model-signing commit `1cb0e75f5794120c431c528d943a6a253b05c3b6`; see `sources/OMS-Reproduction-20261104/baseline/m6/requirements-pinned.txt`. These pins describe recorded conditions, not current releases or a reproducible-build certification.

The setup helper targets x86_64 Linux; the retained procedure assumes Ubuntu and Python 3.12. Offline helpers use the Python standard library and require at least Python 3.9 (`Path.is_relative_to`). Fresh ProVerif builds additionally need OCaml, ocamlbuild and build tools; replay uses GNU time. Inspect `scripts/install_fixed_tools.py` for fixed download URLs and archive hashes. Keep Maude's support files beside its executable. Offline checks do not install dependencies.

## Offline checks

Run from this repository root. Choose a new output directory outside the tree:

```sh
AUDIT=$(mktemp -d)
sha256sum -c SHA256SUMS
python3 -B qa.py --out "$AUDIT/aggregate.json"
python3 -B security_scan.py --out "$AUDIT/security-scan.json"
python3 -B scripts/check_supplement_public.py --out "$AUDIT/supplement.json"
python3 -B scripts/check_e4_sources_public.py --out "$AUDIT/e4-sources.json"
python3 -B scripts/audit_author_evidence.py --out "$AUDIT/author-evidence.json"
python3 -B scripts/test_helpers.py
python3 -B chapter-supplement/build_verdict_table.py --check
python3 -B run.py --record sources/OMS-Reproduction-20261104/runs/repeat-tm-oms_p1_inductive-r1/record.json
python3 -B direct_runner.py
python3 -B scripts/replay_baseline.py --out "$AUDIT/baseline-plan"
```

`qa.py` reparses saved stdout and recomputes recorded aggregates. The baseline contains 487 run records, including one CLI driver, and 1,289 verdict rows; the formal replay plan contains 486 invocations. These are different counting units, not independent theorem counts. The evidence supplement in `evidence/supplement-20261107/` contains 22 saved invocations and 195 verdict rows, including 42 incomplete results. Helper regression tests use saved transcripts and mocked processes, not real proof execution. A heuristic security scan cannot guarantee absence of secrets or grant redistribution rights.

## Optional new formal replay

Commands with `--execute` below **launch tools** and produce new outputs, separate from the saved results. Use an isolated work area, review download sources and choose unused output paths. Setup and version capture are separate from proof execution:

```sh
WORK="$HOME/oms-replay"
mkdir -p "$WORK"
python3 -B scripts/install_fixed_tools.py --dest "$WORK/tools" --with-proverif
python3 -B scripts/install_fixed_tools.py --dest "$WORK/tools" --with-proverif --execute
TAMARIN="$WORK/tools/tamarin/tamarin-prover"
MAUDE="$WORK/tools/maude/maude"
PROVERIF="$WORK/tools/proverif/proverif2.05/proverif"
export PATH="$(dirname "$MAUDE"):$PATH"
python3 -B scripts/capture_environment.py --tamarin "$TAMARIN" --maude "$MAUDE" --out "$WORK/environment"
python3 -B direct_runner.py --tamarin "$TAMARIN" --maude "$MAUDE" --out "$WORK/direct21" --execute
python3 -B scripts/check_direct_results.py --out "$WORK/direct21"
python3 -B scripts/replay_baseline.py --out "$WORK/baseline" --tamarin "$TAMARIN" --maude "$MAUDE" --proverif "$PROVERIF"
python3 -B scripts/replay_baseline.py --out "$WORK/baseline" --tamarin "$TAMARIN" --maude "$MAUDE" --proverif "$PROVERIF" --execute
```

The first setup and baseline commands only plan. `direct_runner.py` checks immutable input hashes and runs linked/succ sequentially with all lemmas selected (`--prove`), `--heuristic=s --bound=24 +RTS -N1 -M600m -RTS`, and a 59-second supervisor per model. The bound controls proof-search depth, not trace length; the heap option does not cap total RSS. Stop on warnings, timeouts, hash or verdict mismatches and retain failed outputs. New timing/proof hashes need not match historical values. New operating-system installation, relocated execution and dependency reinstallation are distinct conditions; saved environment JSON alone cannot establish a clean OS history.

For a single formal invocation, add reviewed tool locations, a new `--out` path and `--execute` to the `run.py --record` command above. The runner rejects CLI/authentication records. New logs belong outside evidence and require separate privacy review before publication.

## Implementation scope and research limits

Implementation replay needs separate environments and isolated copies, not in-place execution under `sources/` or `evidence/`. The filesystem adapter changes deployment bindings; `provenance/filesystem-adapter.diff` records the deployment transformation. [Publication notes](provenance/PUBLICATION-NOTES.md) retain the environment bindings and implementation entry commands. This tree does not provide a one-command replay of every implementation experiment. The six archived Sigstore cases, which the records label S1 to S6 (not the supplement sections), need withheld owner-authorized bundles, model inputs and genuine identity/issuer policies; redaction placeholders cannot replace them. Their saved status remains archived/redacted, not newly reexecuted, and the trust-root warning remains unresolved. The two supplementary local checks in `chapter-supplement/local-checks-20261216/` are runs by the author with model-signing 1.1.1. They stand apart from the experiments E1a to E5, and they are neither formal results nor third-party replication.

The final linked/succ records each report 20 universal lemmas and one existence lemma. Earlier FullPrefix, PrefixClosure, failed and incomplete attempts remain separate. Neither symbolic results nor deterministic loader fixtures establish implementation refinement, general TOCTOU/crash/fork resistance or key-compromise refinement. Honest prior-log abstractions do not establish Merkle-proof verification, monitoring, accountability, stolen-key detection or rollback prevention. High-water policies allow skipped intermediate versions and differ from exact predecessor installation. The finite-prefix characterization combines machine-checked components with external mathematics; it does not constitute a machine proof of the entire characterization. Single-key/Init, non-forking publication and linear consumer-state assumptions exclude crashes, resets and cloning, and do not guarantee latest-version delivery or availability.

For OMS-only input coverage, a loader must not consume excluded paths. Publisher policy should check the SAN of the same leaf certificate whose public key verified the artifact signature. CLI acceptance of an old artifact does not itself observe installation. E4 source-hash matches identify saved bytes, not authenticated historical imports or late-run executable attribution. Consult `chapter-supplement/claim-evidence.csv` for the claims of the chapter, `claim-model-query-log-observation-limits.csv` for claim-specific boundaries and [publication notes](provenance/PUBLICATION-NOTES.md) for adjacent-work references.

## License and provenance

The MIT License in [`LICENSE`](LICENSE) applies to the material in this repository whose copyright the author holds. The copyright holder is the author, Takehiko Mieno, as an individual. The affiliation in this file and in [`CITATION.cff`](CITATION.cff) identifies the author and names no further rights holder. Third-party material keeps its own terms, and where a file or directory carries its own notice, that notice governs. In particular, the 23 source files of model-signing 1.1.1 under `evidence/e4-sources-20261108/OMS-23sources-20261108/OMS-23sources-review-20261107/` remain under the Apache License 2.0 of their upstream project, as the `LICENSE` file and `THIRD-PARTY-ORIGIN.md` in that directory state. [`CITATION.cff`](CITATION.cff) gives the author, the affiliation, the ORCID identifier and the citation metadata of this repository.

The earlier notice `sources/OMS-Reproduction-20261104/baseline/LICENSE` and the historical `CITATION.cff` beside it remain unchanged as frozen evidence. That earlier notice names the same license and the same copyright holder but omits the limitation of liability, so the root `LICENSE` holds the complete text. Earlier exclusion decisions, including an excerpt without an established redistribution basis and the withheld upstream Sigstore bundle, remain documented rather than silently reversed.

Neither these materials nor a clean scan guarantee absence of plagiarism, grammatical errors, personal data or undisclosed rights restrictions. Archived README files and private handoff utilities remain historical evidence, not public instructions; do not execute historical assembly scripts against this tree.
