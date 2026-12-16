# OMS Audit execution provenance / 説明

Collection time UTC: 2026-11-07T03:22:13.766030+00:00

- v1 source: OMS_B35_corrected_195_audit.py
- v2 source: OMS_B35_corrected_195_audit_v2.py
- immutable repository root (`--repo`): `/home/author/oms-cold-check/repo-B`
- new execution batch root (`--batch`): `/home/author/oms-extension-check/batch22`
- `run.py` actual prover subprocess working directory: **per-run output directory**, i.e. `/home/author/oms-extension-check/batch22/runs/<run>` (see repo `run.py`).
- helper `OMS_B35_formal_replay.py` launches `run.py` with cwd: `/home/author/oms-cold-check/repo-B`.
- The current collection script cwd: `/mnt/c/Users/Mieno Takehiko` (**NOT** necessarily historical v1/v2 audit launch cwd).
- The v1/v2 audit script process launch cwd and historical operator shell: **NOT RECORDED** in supplied audit artifacts. Author may add contemporaneous notes only if independently known.

## Previous recommended command lines (reconstructed, NOT captured shell history)

```bash
python3 -B "$HOME/oms-audit-tools/OMS_B35_corrected_195_audit.py" \
  --repo "/home/author/oms-cold-check/repo-B" --batch "/home/author/oms-extension-check/batch22" \
  --out "/home/author/oms-extension-check/audit-195-20261107"

python3 -B "$HOME/oms-audit-v2-tools/OMS_B35_corrected_195_audit_v2.py" \
  --repo "/home/author/oms-cold-check/repo-B" --batch "/home/author/oms-extension-check/batch22" \
  --out "/home/author/oms-extension-check/audit-195-v2-20261107"
```

Do not assert these were verbatim historical shell commands without an original terminal transcript.

## Earlier v1 false positive

20 Tamarin cases were flagged `model_file_missing` by v1 because it mistook `--output=.../proof.spthy` for a second model argument. The supplied `v1_false_positive_model_paths.csv` identifies both the genuine input model and the confused output option. The v1 error label does **not** establish that the genuine input path was absent. v2 excludes option arguments and passed on the prior recorded audit.

## Provenance caveats
- Run logs are raw and may carry absolute local paths or identifiers.
- Results can contain `falsified` and `analysis incomplete`; do not transform those into successes.
- S1-S6 nonpublic authenticated fixtures are not included.
