# OMS formal-analysis research artifacts

Research title: **A Formal Analysis of OpenSSF Model Signing for the AI Model Supply Chain**  
Author: Takehiko Mieno, EPSON AVASYS Corporation  
Contact: [IDENTITY-WITHHELD]  
ORCID: 0009-0002-1646-2333

A valid signature does not by itself determine which files may be loaded, which
publisher is intended, or which release may follow one already installed. These
artifacts make those conditions explicit for a pinned OMS specification and selected
reference-implementation configurations. They accompany a manuscript prepared for
submission; acceptance, publication and public repository availability are not asserted.

## Scope and properties

| Property | Meaning | Boundary |
|---|---|---|
| P1 | Manifest integrity and coverage; same-manifest membership | Strict authenticated scope, not every directory file or arbitrary loader |
| P2 | Acceptance bound to an expected publisher | Chain-only attack assumes the CA also certifies the attacker |
| P3 | No installation of v1 after v2 | Two-release model; four ordering/state variants |
| P4 | Acceptance has preceding evidence for the accepted digest in the trusted log | Not detection of key theft, unauthorised signing or alerts |

ProVerif and Tamarin independently analyse overlapping configurations. Signed ignore
paths and unpinned certificate verification are ProVerif-only. The inductive list
theory has no fixed length bound, but generates fresh contents and emits `Load` during
the verified traversal, before final `Accept`. No concrete-loader refinement or proof
covering arbitrary cross-release content reuse is supplied. See `docs/threat_model.md`.

## Evidence status — 4 November 2026

* Model files and supplied formal-result values are unchanged from the input archives.
* `results/results.csv` is a supplied measurement summary, not a new proof run.
  `results/expected.csv` defines regression expectations; it is not evidence of execution.
* Raw formal-prover transcripts and the inductive timing transcript were not supplied.
  The CSV includes the fixed-size sweep through ten files; the manuscript's eleven-
  and twelve-file values and inductive timing do not have per-run records here.
* `m6/recorded-20261102/` preserves the supplied 2 November CLI CSV and twelve logs:
  twelve accept/reject experiments plus one inspection group covering two bundles
  (fourteen CSV rows, thirteen groups). No added code file is executed.
* The 4 November revision checks packaging, syntax and recorded-data consistency. It
  does **not** rerun formal proofs, benchmarks, CLI experiments or GitHub Actions.
* Sigstore-mode execution, arbitrary update sequences, monitoring, later timestamping
  paths and newer reusable-configuration/filesystem behaviours remain unvalidated.

## Pinned sources

| Component | Selected source |
|---|---|
| OMS specification | v1.0, `spec/v1.0.md`, last-change commit `a0c91e2c930298efb8e8445bf475e4fa217d89cd` |
| Specification repository snapshot | `91bf841e8ccf97a3ed97309387e9298d1ac18ba2` |
| Experimental baseline | `model_signing` v1.1.1, tag commit `49285522a7dfe1ae6ae51f9db2b183029727325a` |
| E4c/E4d only | `1cb0e75f5794120c431c528d943a6a253b05c3b6`, URI-SAN checking from PR #649 |
| Supplied formal toolchain | ProVerif 2.05, Tamarin 1.12.0, Maude 3.5.1 |

Specification and implementation versions are distinct. The source-review cutoff for
these pins is 2 November 2026; these are not claims about the latest upstream release.

## Layout

```text
models/proverif/          supplied symbolic verifier models
models/tamarin/           supplied inductive/stateful models
generators/               fixed-size formal-model generator, not manuscript code
scripts/                  verification, regression and benchmark harnesses
results/                  supplied measurements, expectations and rerun logs
m6/                       offline CLI experiment script, dependency pins, recorded evidence
docs/                     assumptions, specification mapping and claim/evidence index
.github/workflows/        manually triggered verification on a prepared self-hosted runner
```

There are no manuscript sources, TeX classes, figures, PDFs, Word files, rendering
scripts, reference-generation scripts, private keys or virtual environments here.
The generator creates **formal models**, and the benchmark script measures verifiers;
neither creates a paper, table, figure or bibliographic entry.

## Formal rerun

Install the pinned toolchain separately and put its executables on `PATH`. From this
directory, with Python 3 and GNU Make available:

```sh
export LANG=C.UTF-8 LC_ALL=C.UTF-8
make check                         # rerun models and compare expected queries
make bench REPS=10                  # replaces supplied results/results.csv; use a working copy
make scaling REPS=1 KMIN=2 KMAX=10   # optional bounded sweep; expensive at larger lengths
```

`make verify` uses the same checked execution path as `make check`. Full prover output
is saved under `results/rerun-logs/`. A tool error, missing result or mismatched expected
query fails the check. The expectation file covers selected queries, not every helper
lemma; inspect complete transcripts before claiming all lemmas passed. Supplied timing
data are retained until an explicit benchmark run replaces them. The benchmark harness
reports cumulative child-process peak RSS, not isolated per-model memory.

The workflow uses a **self-hosted Linux x64 runner with the pinned tools installed**;
it is manual-only and has not been executed for this revision. It avoids silently
downloading unverified toolchain archives. Trigger it only on a runner and source
revision the repository owner trusts.

## CLI rerun

Follow `m6/README.md` to create separate release and pinned environments. The script
writes local test keys and files only inside a fresh workspace. Keep that workspace
private and outside version control. It never executes the added marker files.

```sh
MS_MAIN=/absolute/path/to/pinned-env/bin/model_signing make m6
```

Without `MS_MAIN`, E4c/E4d are skipped; that is not the complete reported experiment set.
No GitHub upload or remote publication has been performed by preparing this directory.

## Citation and licence

See `CITATION.cff` and the supplied `LICENSE`. The citation identifies a research
artifact, not an accepted chapter or a future release. Original licence terms remain
unchanged.
