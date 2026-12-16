# OMS reviewer reproduction evidence — restricted, not published

This package was assembled on 2026-11-06 for the authentication/deployment-condition major revision. It contains recorded evidence, models, generators, navigation and explicitly conditional replay instructions. **It is not a one-command recreation of all experiments.** No prover, signing, verification experiment, loader experiment or OIDC flow was rerun in this assembly. See `README-ja.md` for the complete instructions and limitations.

## Start here

- `claim-model-query-log-observation-limits.csv`: 13 original claims plus 2 latest Direct rows, models, queries/lemmas, logs, observations and limits.
- `case-run-model-index.csv`: all 532 selected `record.json` invocations, including tool-version runs, not 532 independent experiments.
- `implementation-case-index.csv`: implementation observations and their raw sources.
- `qa/aggregate.json`: offline comparison of all 487 baseline records, 1,289 verdict rows, 47 measurement groups and 33 generated models.
- `provenance/copy-ledger.json`: source/copy hashes and explicit email redactions. Recorded counts and timings were not changed.
- `provenance/fixture-decisions.json`: individually reviewed public test material and withheld authentication fixtures.
- `SHA256SUMS`, `inventory.json`: final relative-path inventory.

## Offline audit (Python standard library)

From the extracted package root:

```sh
python3 -B qa.py --out /tmp/oms-review-qa/aggregate.json
python3 -B security_scan.py --out /tmp/oms-review-qa/security-scan.json
sha256sum -c SHA256SUMS
```

Timing uses the recorded wall time, exclusive `statistics.quantiles(n=4)` quartiles and per-invocation GNU time RSS, not cumulative child RSS. Historical `bench.py`, old results, Makefile and CI recipes are quarantined under `historical-not-authoritative/` and are not the authoritative measurement path. New measurements are not recovered evidence of historical 4.6 s / 104 MB claims.

## Formal replay: dry-run first

Install and inspect your own ProVerif 2.05, Tamarin 1.12.0, Maude 3.5.1 and GNU time. Acquisition URLs/hashes and recorded version output remain in the source evidence. No binaries or virtual environments are included.

```sh
python3 -B run.py --help
python3 -B run.py --record sources/OMS-Reproduction-20261104/runs/repeat-tm-oms_p1_inductive-r1/record.json
```

`--execute`, explicit tool locations and a new `--out` directory opt into ONE recorded formal invocation. Historical root paths are mapped to packaged models only in the replay plan; raw logs are not rewritten. Recorded limits, lemma selections, RTS, heuristic and bound options are retained. CLI/auth invocations are refused. This assembly checked syntax/help/dry-run only; it does not claim dynamic replay success or equal runtimes on another machine.

## Implementation replay prerequisites

Use isolated work copies, never execute source scripts inside recorded evidence. Baseline CLI uses model-signing 1.1.1. E4c/E4d additionally require a separate CLI at commit `1cb0e75f5794120c431c528d943a6a253b05c3b6`, selected through `MS_MAIN`; otherwise those two cases are skipped. Tokenizers fixtures use 0.22.1. Complete recorded dependency listings are retained.

The original filesystem runner asserts an absolute root and specific environment paths. `adapters/filesystem_runner.py` changes only those deployment bindings, with a complete diff/hash/replacement ledger. Copy the adapter into a new empty work directory. Set `OMS_RECORDED_SOURCE` to the packaged baseline directory, `OMS_AUDIT_ENV` to the 1.1.1 environment, `OMS_LOADER_PYTHON` to the Tokenizers Python, and `OMS_MODEL_SIGNING_SOURCE` to the installed Python package directory. Invoke that work copy with the audit Python and a fresh `--run-id`. Generated local keys stay private; never distribute the resulting work directory wholesale. Adapter execution was not tested beyond AST/help.

## Authentication and missing fixtures

Personal-email-bearing author bundles, certificates, expected policies, authentication archives, tokens and caches are withheld. The upstream email-bearing public bundle is also conservatively withheld; public origin alone was not treated as permission. Redacted verification logs/metadata are retained, but **the package cannot independently replay S1–S6 without an owner-authorized bundle, model files and real expected identity/issuer policy**. An existing authorized bundle can be verified without fresh OIDC login; recreating a signing session requires interactive owner/CI authentication. Network trust retrieval may still be necessary. Do not use redaction placeholders as identity policies.

Synthetic local public test keys/certificates were inspected individually; no private-key bytes are shipped. A heuristic secret scan is not a proof of absence of arbitrary encodings or of redistribution rights.

## Proof boundary

Historical FullPrefix's two 17-lemma packages and PrefixClosure's issuer-only successes/unfinished searches remain unchanged. **Latest `direct-proof/` separately records linked and succ final-clean ALL-21/21 success, including direct G/O**, with seven complete recorded attempts, all proofs, models, evidence, report/status and source scripts; binaries are excluded. Independent static audit is completed without a blocking issue within its scope; author replay and independent prover rerun remain unperformed. The audit and `direct-proof/AUDIT-ADDENDUM.md` explain provenance and limits. These are recorded tool results statically checked during integration, not new prover executions.

`python3 -B direct_runner.py` is a dry run. With explicitly installed tools, `--execute --tamarin /path/to/tamarin-prover --maude /path/to/maude --out /new/output` runs both models sequentially from immutable-hash-pinned clean inputs, not existing proof files, using ALL `--prove`. Syntax/help/dry-run/relocation were checked, not dynamic proof replay. The saved help and independent static audit identify `--bound=24` as proof-search depth, not a 24-update/transition/session trace limit. Same-binary help provenance and pristine source-build reproduction are not certified. `P3-GO-HISTORICAL` and `P3-GO-LATEST21-*` are separate navigation rows.

Git revision comes from the final proof footers, not the standalone version log, which failed because Maude was absent from PATH. Final 06/07 explicitly selected Maude and recorded normal checks. Raw report/version/dependency records are preserved verbatim. Sources' null `induction_hypothesis` values reflect explicit-attribute parsing, not absence of induction in the actual proofs. The dependency JSON is a conservative availability list, not a dynamic-minimal DAG. G uses induction; O uses simplify with established lemmas. The parent's plot script reads packaged `sources/OMS-Reproduction-20261104/measurements.csv` as its preferred data input; neither the script, figures nor manuscript were edited or executed here.

Neither the new formal result nor the historical mathematical theorem establishes implementation/crash/fork/key-compromise refinement. Snapshot observations are restricted deterministic Tokenizers fixtures, not general loader/TOCTOU/crash guarantees. S5 is a structural parse rejection, S6 a cryptographic inclusion-proof alteration control; neither demonstrates monitoring or compromise detection.

The parent's static provenance check confirms that the retained Tamarin archive SHA-256 `201be06f469e47cff554df6ca93db8366fc2c69d70c61fcbd1370a1074b469c6` matches the download manifest and that its executable member matches the live executable SHA-256 `9d3fcbaa65aeea244cff5b8074338d129427161cc8b02e5aee72d30ee072acc9`. The distributed archive binary already carries the dirty marker; this is not evidence of sandbox-specific modification. It does not certify clean sources, a source-diff audit or a reproducible build. The parent JSON is copied verbatim to `provenance/tool-provenance-addendum.json`, with its copy hash recorded in `qa/audit-addendum-check.json`. Neither the archive nor executable is distributed; no experiments were rerun.

This archive is a private handoff, not a public repository or DOI deposit. Use an approved confidential reviewer supplement channel. Source license notices are retained; no blanket redistribution license is invented. Manuscripts, figures, purchased PDFs and other contributors' directories were not edited.
