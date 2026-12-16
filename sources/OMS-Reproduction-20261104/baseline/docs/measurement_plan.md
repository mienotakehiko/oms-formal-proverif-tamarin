# Measurement and evidence status

## Supplied formal summaries

`results/results.csv` records verdicts and ten-repetition timings for fixed models and
the generated sweep through ten files. `results/environment.txt` records the supplied
environment. Formal proofs and timings were not rerun in the 4 November editorial
revision. Raw formal transcripts, the eleven/twelve-file scaling runs and the inductive
timing transcript were not present in the input archives. Expectations for the
inductive model exist in `results/expected.csv`, which is not an execution record.

`scripts/bench.py` retains the original cumulative child-process RSS measurement.
Treat memory as a process-family high-water upper bound, not isolated per-model RSS.
Run benchmarks in a working copy because explicit benchmark execution replaces the
supplied CSV. Compare per-repetition verdicts and inspect raw logs for failures.

## Regression coverage

`make check` runs the supplied models once and compares expected query identifiers.
It does not by itself enforce expectations for every helper/sanity lemma. No all-lemma
claim should rest only on this selected regression file. Query identifiers are version
sensitive. The revised harness preserves full transcripts and rejects nonzero tool
exit codes. Tool failure is not an attack or a successful rejection.

## CLI evidence

`m6/recorded-20261102/` contains the supplied twelve verification logs and fourteen-row
CSV: twelve accept/reject experiments and two bundle counts grouped as E5. The final
2 November run replaces earlier dependency-failed attempts. No CLI run occurred in
the 4 November editorial revision. Sigstore, loader execution, monitoring and concrete
countermeasure integration remain unexecuted.

## Future measurements

Before submission, rerun all formal theories with raw transcripts, verify all helper
and reachability lemmas, repeat timings with per-run memory measurement, and reconcile
the scaling figure with complete run data. Arbitrary update sequences, realistic
content reuse and concrete-loader refinement require modelling work, not just reruns.
