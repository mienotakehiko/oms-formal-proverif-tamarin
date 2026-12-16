# Supplementary local checks of release v1.1.1

Author: Takehiko Mieno, Business Development Division, EPSON AVASYS Corporation, Nagano, Japan

Section IX of the chapter reports two tests of `model_signing` 1.1.1 that bound the reading of its results. This folder holds the scripts and the records of both tests. Section S7 of the supplement in [`../README.md`](../README.md) summarizes them.

The author ran both checks on 16 December 2026. They observe one release in a local test setup. They test no prediction of the symbolic models, and they do not count among the experiments E1a to E5. They are no formal result and no replication by a third party.

## Contents

| Path | Purpose |
| --- | --- |
| `a_cert_time/make_certs.py` | Creates two test authorities and five leaf certificates for check A |
| `a_cert_time/run_a.sh` | Check A: the time at which `certificate` mode validates the chain |
| `b_unlistable_dir/run_b.sh` | Check B: a subdirectory that neither the signer nor the verifier can list |
| `author-run/checks.csv` | Exit status of every signing and verification command in the run of the author |
| `author-run/run.json` | Environment, hashes and condition checks of that run |
| `author-run/SHA256SUMS` | Hashes of the two record files of that run |
| `reference-run/a_cert_time_model-signing-1.1.1.txt` | Console output of check A in the reference run |
| `reference-run/b_unlistable_dir_model-signing-1.1.1.txt` | Console output of check B in the reference run |

The records name check A item `a` and check B item `b`.

## Results

| Check and case | Condition | Signing | Verification | Message of the verifier in the reference run |
| --- | --- | --- | --- | --- |
| A `expired` | Leaf certificate valid from 1 to 11 January 2021 | Exit 0 | Exit 0, accepted | `Verification succeeded` |
| A `current` | Leaf certificate valid on the test date | Exit 0 | Exit 0, accepted | `Verification succeeded` |
| A `future` | Leaf certificate valid from 1 to 11 January 2035 | Exit 0 | Exit 0, accepted | `Verification succeeded` |
| A `before_ca` | Leaf certificate valid from 1 to 11 June 2019, before the validity period of its authority begins in 2020 | Exit 0 | Exit 1, rejected | `certificate is not yet valid` |
| A `other_ca` | Leaf certificate valid on the test date, issued by an authority that the verifier does not trust | Exit 0 | Exit 1, rejected | `self-signed certificate in certificate chain` |
| B `initial` | Subdirectory with mode 0111, signer and verifier without root rights | Exit 0 | Exit 0, accepted | `Verification succeeded` |
| B `control` | Same model and same signature, subdirectory with mode 0755 | No new signature | Exit 1, rejected | `Extra files found in model 'model': unlisted_dir/unhashed_file.txt` |

The exit values come from `author-run/checks.csv`. The reference run shows the same seven verification results and supplies the quoted messages.

## Check A: time of the chain check

In release v1.1.1, the file `src/model_signing/_signing/sign_certificate.py` sets the time of the certificate store to the start of the validity period of the leaf certificate in lines 209 and 210 and validates the chain in line 225. The verifier therefore evaluates the chain at that time and not at the current time. The file has the SHA-256 value `f2a8a06b180da180b7119996c20f615fc7d0dc3e2c71826e9ea627bb9eaa672e`. The archived copy under `evidence/e4-sources-20261108/OMS-23sources-20261108/OMS-23sources-review-20261107/sources/model_signing/_signing/` has the same value, and `author-run/run.json` records it for the installed file of the run of the author.

The cases `expired` and `future` show the consequence. The verifier accepts one bundle whose leaf certificate expired in 2021 and one bundle whose leaf certificate becomes valid in 2035. The case `before_ca` shows that the authority must be valid at the start of the validity period of the leaf certificate. The case `other_ca` shows that the trust anchor still decides. Expiry of the leaf certificate therefore sets no time limit on an old signature in this release.

Upstream pull request 664, commit `8337cbc` of 17 September 2026, removes the two lines, so the chain check uses the current time, and it adds a validity check at signing. Pull request 620 later uses the time of a trusted timestamp when the bundle carries one. No release tag contains these changes on 16 December 2026, when v1.1.1 is still the latest release.

## Check B: a subdirectory that cannot be listed

The script creates the subdirectory `model/unlisted_dir` with one file and sets its mode to 0111. That mode permits search and denies listing, so a process without root rights can open a file by name and cannot enumerate the directory. Signing and the first verification both pass over the subdirectory without an error. The signed manifest lists `normal/a.txt` and `weights.bin` and omits `unlisted_dir/unhashed_file.txt`, and the default verifier accepts the model. After the script restores mode 0755, the verifier rejects the same model with the same signature because it finds the extra file. This control agrees with experiment E1b.

The condition differs from W1 and W2. The verifier runs with its default behavior, without tolerance of unsigned files and without a signed exclusion. The symbolic models give the verifier every delivered file, so this case lies outside the abstraction, as Section IX of the chapter states.

Upstream pull request 652, commit `a8f6a4f` of 14 December 2026, raises an error for a directory that the tool cannot list. The change postdates the review date of 2 November 2026, so Table S1 of the supplement does not list it.

## How to repeat the checks

A repetition is a new execution and no offline check. It installs packages from the Python Package Index, creates new test keys and certificates and writes to a work directory outside this repository. Check B needs a user without root rights, because the root account ignores the missing read permission. Run the commands from the repository root:

```sh
WORK="$HOME/oms-local-checks"
mkdir -p "$WORK"
python3 -m venv "$WORK/env"
. "$WORK/env/bin/activate"
python -m pip install model-signing==1.1.1 sigstore==4.0.0 cryptography==46.0.7 pyOpenSSL==25.3.0
bash chapter-supplement/local-checks-20261216/a_cert_time/run_a.sh "$WORK/a"
bash chapter-supplement/local-checks-20261216/b_unlistable_dir/run_b.sh "$WORK/b"
```

Each script prints the exit status of every command, and the table above gives the expected values. The work directories hold test keys. Delete them after the run and publish none of them.

## Records and provenance

The author used the generative AI tool Claude to prepare the checks. The tool wrote the three scripts and ran them on 16 December 2026 in a Linux container with Python 3.13.18, with check B under the account `nobody`. The folder `reference-run/` holds the complete console output of the run of the final scripts.

The author then ran the unchanged scripts on the author's own machine under the Windows Subsystem for Linux with Python 3.12.3. A helper script of the author compared that run with the reference run and wrote `author-run/checks.csv` and `author-run/run.json`. The helper, the console logs and the work directories of that run stay with the author. `run.json` records the SHA-256 values of the helper, of both shell scripts and of both console logs, together with the value of the archive in which the author received the scripts and the reference logs. That archive is no part of this repository.

Both runs used `model_signing` 1.1.1 with `sigstore` 4.0.0, `cryptography` 46.0.7 and `pyOpenSSL` 25.3.0.

| File | SHA-256 |
| --- | --- |
| `a_cert_time/make_certs.py` | `1949f6361b9c25baf7ad6fbbabf61c1d15ec944154f191efb6d763b21c63e5d2` |
| `a_cert_time/run_a.sh` | `770aef7611e9930c0863725c940e1d13fa60efc9bcef72bfc9ce91f05a63ff49` |
| `b_unlistable_dir/run_b.sh` | `d701a4488265138817029e8959227711a666a069d898fc6045c7d5a2d6357b11` |
| `reference-run/a_cert_time_model-signing-1.1.1.txt` | `bd1b74c51f14fea3cf77c1b38a5ffc99a16643cc8c34f43cf52fa1eca77b7555` |
| `reference-run/b_unlistable_dir_model-signing-1.1.1.txt` | `9a1db79813149c6f86696f4c048fdeb21e8f10c5eedbff0224ab0455ac4877b4` |

The values of the two shell scripts equal the fields `script_sha256` in `author-run/run.json`. Check the two record files of the author with `sha256sum -c SHA256SUMS` inside `author-run/`.

## Limits

- Check A uses a private test authority and no timestamp. It does not cover `sigstore` mode.
- Check A installs nothing and exercises no rollback. It shows that expiry of the leaf certificate does not end the acceptance of a signature in this release. It does not show a deployed rollback.
- Check B loads nothing and executes nothing, and it adds no file after signing. It depends on the permission semantics of Linux, and other platforms may behave differently.
- Each check ran in two environments with the same results. Neither run is a replication by a third party.
