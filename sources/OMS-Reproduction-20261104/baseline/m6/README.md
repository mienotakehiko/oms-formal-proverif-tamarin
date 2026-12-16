# Offline CLI observations

These experiments test selected acceptance/rejection predictions, not every formal
property. They neither execute added Python marker files nor test Sigstore mode,
monitoring, arbitrary loaders or implemented rollback countermeasures.

## Recorded evidence

`recorded-20261102/m6_results.csv` contains twelve accept/reject rows (E1a--E4d)
and two log-count rows under E5: **fourteen observations in thirteen groups**.
The twelve accompanying logs contain successful verification or specific verification
errors. They were supplied in the 2 November revision archive and were not rerun on
4 November. E5 records zero `tlogEntries` in both bundles; it is a structural observation,
not a key-theft experiment. No raw E5 transcript or bundle was supplied for redistribution.

| IDs | Question | Recorded result |
|---|---|---|
| E1a, E3a, E4d | Normal verification controls | accept |
| E1b | Added unlisted file, strict verifier | reject |
| E1c | Added unlisted file, unsigned-file tolerance | accept |
| E1d | Listed content changed despite tolerance | reject |
| E2a | Added file inside signed exclusion | accept |
| E3b | Replay genuine v1 after v2 | accept |
| E3c | v1 files with v2 bundle | reject |
| E4a | Another identity certified by the trusted CA, chain-only policy | accept |
| E4b | Different verification key | reject |
| E4c | Same unexpected identity, expected URI pinned | reject |
| E5 | Log entries in key and certificate bundles | 0 in each |

## Environments

Use Python virtual environments and the supplied full dependency lists. The release
environment runs all tests except E4c/E4d. The pinned environment runs those two tests
and may still report package version 1.1.1; the commit, not that display, distinguishes it.

```sh
python3 -m venv .venv-release
.venv-release/bin/pip install -r m6/requirements-release.txt
python3 -m venv .venv-pinned
.venv-pinned/bin/pip install -r m6/requirements-pinned.txt
```

Dependency installation needs network access. The experiments themselves use local
key and certificate modes. OpenSSL and Bash must be available.

```sh
PATH="$PWD/.venv-release/bin:$PATH" \
MS_MAIN="$PWD/.venv-pinned/bin/model_signing" \
bash m6/run_m6.sh
```

The script creates a fresh workspace, writes `m6/m6_results.csv`, and checks normal
controls, expected outcomes and dependency/usage failures. Preserve the workspace logs
privately for inspection; never publish its generated private keys. An optional path
argument must identify a new or empty workspace. The supplied recorded CSV remains
under `recorded-20261102/` and is not overwritten by a rerun.

The marker files contain harmless comments and are never imported. Acceptance shows
only that the verifier tolerates a file; harmful use depends on an external loader.
P3 checks a stateless CLI baseline, not a stateful deployment policy. E4a assumes a
shared trust anchor; publisher-exclusive roots or external identity policies differ.

Sigstore execution needs its own authenticated test plan and remains unperformed here.
No exact future log-count result or compromise-detection guarantee is asserted.
