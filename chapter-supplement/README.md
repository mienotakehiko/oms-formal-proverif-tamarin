# Supplement to the chapter "A Formal Analysis of OpenSSF Model Signing for the AI Model Supply Chain"

Author: Takehiko Mieno, Business Development Division, EPSON AVASYS Corporation, Nagano, Japan

The chapter has a limit of twenty pages. This supplement carries the details that the chapter cites as Supplement S1 to S8. Every statement here refers to saved evidence in this repository. Reading this supplement launches no prover and repeats no experiment.

## How the chapter and the supplement fit together

| Supplement section | Content | Cited from chapter section |
| --- | --- | --- |
| S1 | Pinned versions, sources and later upstream changes | II.B, IX |
| S2 | Extended positioning against prior work | III |
| S3 | Model inventory and recorded verdicts | VI.A |
| S4 | Update chains: lemmas, proof strategy and the prefix theorem | VI.E |
| S5 | Cost of reproducing the analyses | VI.G |
| S6 | Author replays and audit of the saved evidence | VI.G |
| S7 | Implementation observations in detail | VII, IX |
| S8 | Scope of the evidence, access and remaining obligations | IX |

Files in this folder:

| File | Purpose |
| --- | --- |
| `README.md` | This supplement |
| `claim-evidence.csv` | Every claim of the chapter with the model, the query or lemma, the recorded result and the scope note |
| `verdicts-by-model.csv` | Every query and lemma of the 22 cited models with the recorded verdict |
| `build_verdict_table.py` | Rebuilds `verdicts-by-model.csv` from saved outputs and checks `claim-evidence.csv` against it |
| `figures/fig-s1-generated-instance-cost.png` | Figure S1 |
| `local-checks-20261216/` | Scripts and records of the two supplementary local checks of Section S7 |

Check the two tables against the saved prover outputs from the repository root:

```sh
python3 -B chapter-supplement/build_verdict_table.py --check
```

The check reads saved outputs only. It reports 136 verdict rows and confirms that each of the 51 formal rows in `claim-evidence.csv` names a verdict that a saved output records.

Labels follow the chapter. P1 to P4 are the security properties. W1 to W5 are the conditional weaknesses. M1 to M5 are the countermeasures. E1a to E5 are the experiments with the reference command line interface (CLI). Checks A and B are the two supplementary local checks of Section S7, and they belong to none of these groups.

## S1 Pinned versions and sources

The specification and the reference implementation use separate version numbers. Table S1 lists every pinned revision.

Table S1. Pinned revisions.

| Item | Pinned revision | Note |
| --- | --- | --- |
| OMS specification | `spec/v1.0.md` at commit `a0c91e2c930298efb8e8445bf475e4fa217d89cd` | Last change of the normative file on 15 May 2026 |
| Specification repository | Reviewed head `91bf841e8ccf97a3ed97309387e9298d1ac18ba2` | Its version history links the current bundle layout to implementation v1.1.0 and later |
| Reference implementation | `model_signing` v1.1.1, tag commit `49285522a7dfe1ae6ae51f9db2b183029727325a` | Released on 10 October 2025. Baseline for all experiments except E4c and E4d |
| Identity pinning option | Upstream commit `1cb0e75f5794120c431c528d943a6a253b05c3b6` of 26 July 2026 | Pull request 649 adds `--san-uri`. This source still reports package version 1.1.1 |
| Upstream snapshot | Commit `5b8efd57` of 26 October 2026 | Reviewed on 2 November 2026. It is no released tag |
| ProVerif | 2.05 | Archive hash in `sources/OMS-Reproduction-20261104/tool-manifest.json` |
| Tamarin Prover | 1.12.0 with Maude 3.5.1 | The Tamarin binary reports local uncommitted build changes. Its bytes equal the member of the release archive whose hash the download manifest records |
| Python packages | `sigstore` 4.0.0, `pyOpenSSL` 25.3.0, `cryptography` 46.0.7, Tokenizers 0.22.1 | Full lists in `sources/OMS-Reproduction-20261104/baseline/m6/` |

Implementation v1.1.0 introduced tolerance of unsigned files in the CLI and the propagation of signed ignore paths. Version v1.1.1 fixes a type error in default signing through the programming interface. A return to v1.1.0 would add that known error and improve no coverage. The specification writes the tolerance option as `--ignore-unsigned-files`. The released CLI writes `--ignore_unsigned_files`. Both spellings denote the same policy, and later upstream revisions standardize the form with hyphens.

Five upstream changes after v1.1.1 matter for the reading of the results.

| Change | Effect | Relation to the chapter |
| --- | --- | --- |
| Pull request 649, commit `1cb0e75f` of 26 July 2026 | Optional check of the URI in the Subject Alternative Name for certificate verification. Defaults stay unchanged | Countermeasure M3. Experiments E4c and E4d use this commit |
| Pull request 650, commit `6208d21` of 26 July 2026 | Scopes the hashing configuration to one verification call, so ignore paths no longer leak across calls that share a configuration object | Shows why a result for the strict symbolic model does not assure a whole implementation. The CLI experiments start a fresh process each time and do not exercise this case |
| Pull request 667, commit `29ab573` of 14 September 2026 | Applies the symbolic link policy of the manifest during verification | Symbolic links lie outside the abstraction |
| Pull request 664, commit `8337cbc` of 17 September 2026 | Checks certificate chains at the current time instead of the start of the validity period of the leaf certificate, and rejects an expired or not yet valid certificate at signing | Release v1.1.1 accepts a bundle whose leaf certificate has expired or is not yet valid (check A in Section S7), so expiry of that certificate sets no time limit on an old signature there. The certificates of E4a to E4d lie inside their validity period, so those results do not depend on this change. Pull request 620 later checks the chain at the time of a trusted timestamp when the bundle carries one |
| Pull request 620, commit `e0bba73a9f513fa34b087e288f0f1c989e83709c` of 23 October 2026 | Adds trusted timestamps under RFC 3161 for certificate signing | Timestamp verification changes reasoning about certificate time and needs a trust model for the timestamp authority. It does not remember the newest installed release |

The recommended baseline for a reader who wants to repeat the experiments is specification v1.0 with implementation v1.1.1, plus the commit of pull request 649 for the two tests of identity policy. No model or experiment here covers a newer verification path. A study of the latest branch should first add tests for a reused configuration object, file system semantics and a model of trusted time.

## S2 Extended positioning against prior work

Table S2 extends Table 1 of the chapter. An entry reports the focus of a study. A study of another protocol is not weaker because it lacks a theorem about OMS.

Table S2. Positioning against selected prior work.

| Work | Target | Formal analysis | OMS list proof of any length | Rollback | Identity | Evaluation |
| --- | --- | --- | --- | --- | --- | --- |
| Zhao et al., Digregorio et al. | Model hubs and loaders | No | No | No | No | Measurement |
| Arif et al. | Wrapper and metadata poisoning | No | No | No | No | Measurement |
| Meiklejohn et al. | Model signing and dataset verifiability | Dataset guarantees | No | No | Design | Prototype |
| Brodzik and Mazurczyk | Four signing constructions | Design equations | No | No | Public key infrastructure | Rust prototype with benchmarks |
| Okafor et al. | Trust in signing context | Yes | No | Policy updates | Policy and context | Prototype |
| Gan and Ghodsi | Model authentication on graphics processors | No | No | No | Sigstore | Performance |
| Dhekne | Integrity checks before loading | No | No | States replay as a limit | No | Scenarios |
| Kliukovkin | Model serving | No | No | Discussed | Policy design | Delivery measurements |
| Liu and Tsai | Derivation of quantized artifacts | Mathematical analysis | No | No | Provenance | Build study |
| Feretzakis and Papaspyridis | Offline updates of knowledge packs | No | No | Layered checks | Signer trust | Experiments |
| Samuel et al. | Software updates with TUF | No | No | Yes | Yes | Deployment |
| Boureanu, Lorch et al. | Automotive updates with Uptane | Yes | No | Yes | Yes | Protocol evaluation |
| Golaszewski et al. | Media provenance with C2PA | Yes | No | No | Yes | Implementation |
| The chapter | OMS v1.0 | Yes, ProVerif and Tamarin | Yes, with fresh content | Yes, ablation and chains | Yes | CLI and fixtures |

Notes on single entries:

- Brodzik and Mazurczyk publish construction equations, a qualitative security discussion and benchmarks. Their chained scheme links components inside one model. It establishes no rollback resistance of a consumer across releases, and its processing times are not comparable with prover run times.
- Dhekne assumes a trusted reference state and can use a shared secret. The design gives neither public publisher authentication nor safe deserialization.
- Kliukovkin measures the delivery path and streaming hashes. The proposed integrity design was under community review at the time of the study, and the study measures no complete signature verification.
- Liu and Tsai separate the signature on a derived artifact from proof of faithful derivation. OMS can authenticate several released files and is not restricted to weights.
- Okafor et al. address the conditions under which signing occurred. P2 asks only whether OMS acceptance binds to an expected publisher. It tolerates no compromise of an identity provider and proves no attestation of signing context.
- The whitepaper by Golaszewski et al. on arXiv (2604.24890) summarizes their technical study and adds no separate evidence. The chapter cites the technical study only.
- Cheval et al. and Treitz and Künnemann prove properties of transparency protocols with explicit Merkle structures and of accountability in Certificate Transparency. P4 proves neither.
- CHAINIAC validates update histories efficiently. A policy that requires installation of every intermediate release is a different question.

The chapter claims none of the following as new: model signing, identity pinning, hashing of several files, rollback attacks, high-water marks or transparency logs. Its target is the pinned OMS specification and selected configurations of the reference implementation.

## S3 Model inventory and recorded verdicts

The chapter cites 22 models: 9 in ProVerif and 13 in Tamarin. Table S3 lists them. The column of results counts `all-traces` lemmas and correspondence queries that hold, counterexamples, and reachability checks. `verdicts-by-model.csv` gives every row with its step count and the path of the saved output.

Table S3. Models cited by the chapter.

| Tool | Model | Purpose | Holds | Counterexample | Reachability |
| --- | --- | --- | ---: | ---: | ---: |
| ProVerif | `oms_p1_strict.pv` | Default verifier, two files | 2 | 0 | 1 |
| ProVerif | `oms_p1_ignore_unsigned.pv` | W1: tolerant verifier, loader reads the directory | 1 | 1 | 1 |
| ProVerif | `oms_p1_ignore_unsigned_fixed.pv` | M1: tolerant verifier, loader follows the manifest | 2 | 0 | 1 |
| ProVerif | `oms_p1_ignore_paths.pv` | W2: signed exclusion, loader reads the excluded path | 1 | 1 | 1 |
| ProVerif | `oms_p2_identity.pv` | W3 and M3: pinned identity against chain only | 1 | 1 | 1 |
| ProVerif | `oms_p3_stateless.pv` | W4: two releases, verifier without state | 0 | 1 | 1 |
| ProVerif | `oms_p4_tlog.pv` | W5 and M5: acceptance with and without a log entry | 1 | 1 | 1 |
| ProVerif | `p1_manifest_two.pv` | Two entries, reuse of content, signed release identifier | 3 | 1 | 2 |
| ProVerif | `p1_unique_names.pv` | Two entries, verifier rejects equal names | 2 | 0 | 1 |
| Tamarin | `oms_p1_ignore_unsigned.spthy` | P1a coverage for two files, strict and tolerant | 1 | 1 | 2 |
| Tamarin | `oms_p1_inductive.spthy` | P1 for lists of any length | 13 | 1 | 1 |
| Tamarin | `oms_p1_verify_then_load.spthy` | Consumption after strict completion | 17 | 1 | 2 |
| Tamarin | `oms_p2_certificate_identity.spthy` | W3 and M3 with an abstract authority | 1 | 1 | 2 |
| Tamarin | `oms_p3_base_final.spthy` | W4: baseline without state | 1 | 1 | 1 |
| Tamarin | `oms_p3_ablA.spthy` | Signed version only | 1 | 1 | 1 |
| Tamarin | `oms_p3_ablB.spthy` | Consumer state only | 1 | 1 | 1 |
| Tamarin | `oms_p3_fixed_final.spthy` | M4: signed version and monotonic state | 2 | 0 | 1 |
| Tamarin | `oms_p4_tlog.spthy` | W5 and M5, authenticity under a fixed key | 2 | 1 | 1 |
| Tamarin | `toctou_reopen.spthy` | Loader opens the path again after the check | 0 | 1 | 2 |
| Tamarin | `toctou_snapshot.spthy` | Loader consumes a checked snapshot | 1 | 0 | 2 |
| Tamarin | `linked-final-clean.spthy` | M4: update chain with fresh identifiers | 20 | 0 | 1 |
| Tamarin | `succ-final-clean.spthy` | M4: update chain with a public successor function | 20 | 0 | 1 |

The baseline models reside in `sources/OMS-Reproduction-20261104/baseline/models/`, the two extensions in `sources/OMS-Reproduction-20261104/extensions/`, the models with two entries and the two snapshot theories in `sources/OMS-Completion-20261104/formal/models/`, and the two chain theories in `direct-proof/models/`.

Three reading rules apply. A reachability check shows that the model admits an honest execution, so a safety result does not hold vacuously. A ProVerif query of the form `not event(...)` with the result false is such a check and no attack. ProVerif reconstructed a trace for every correspondence query that it reports as false.

The meaning of the main terms follows the chapter.

- **Unbounded length.** For P1, length is the number of entries in the signed list. The inductive statement ranges over every finite list that the model generates. It measures no byte size, no shard layout and no parser. The generation rule creates fresh content for every entry, so the model restricts the permitted releases. For the chain theories, the bound that disappears is the number of updates in a finite trace.
- **Verified.** A positive verdict applies to the named query or lemma in the exact recorded model. In the list theory, the action `Load` marks a checked entry during the walk. The extension separates `Checked`, `Validated` and `Consume`.
- **Rollback resistance.** In the comparison with two releases, the forbidden transition is installation of the older signed release after the newer one. In the chain theories, an edge contains the signing key, the previous state identifier, the next state identifier and the content. The lemmas on reinstallation and revisits concern state identifiers. Different identifiers may carry identical content.
- **Log evidence.** P4 relates an acceptance event to an earlier log event for the same digest. The lemma names `p4_detectable_sigstore` and `p4_detectable_key` are historical. They express log evidence and no detection.

A generator script, `sources/OMS-Reproduction-20261104/baseline/generators/gen_p1_nfiles.py`, produces ProVerif instances with a fixed number of entries. Each instance carries a coverage query and a reachability query. Section S5 reports their cost.

## S4 Update chains: lemmas, proof strategy and the prefix theorem

### Models and assumptions

Both chain theories keep the signature check `Eq` and the restriction `Once` of the original models. Initialization creates one key, one linear publisher state `Pub` and one linear consumer state `Hwm`, both at `'zero'`. Publication signs the entire edge of previous identifier, next identifier and content. Installation checks that signature and consumes the current `Hwm` whose value equals the previous identifier. The linked theory generates a fresh successor identifier at each publication. The successor theory uses the free public constructor `succ`. The two theories satisfy separate theorems. Future fresh identifiers and public successor terms differ in predictability, so the supplement claims no equivalence over all terms.

The theories contain no publication fork, no duplicated consumer state, no crash, no reset, no key rotation and no rule for key compromise.

### Lemma inventory

Each theory holds seventeen original lemmas and four added lemmas. Table S4 gives the step counts of the final runs `direct-proof/runs/06-linked-final-clean` and `direct-proof/runs/07-succ-final-clean`.

Table S4. Lemmas of the two chain theories with recorded proof steps.

| Lemma | Kind | Linked | Successor | Statement |
| --- | --- | ---: | ---: | --- |
| `key_secret` | `all-traces`, `sources` | 14 | 14 | The signing key stays secret |
| `signature_origin` | `all-traces`, `sources` | 11 | 11 | Every known signature comes from the publisher or from a known key |
| `hwm_key_origin` | `all-traces` | 7 | 7 | Every consumer state belongs to the initialized key |
| `issued_unique` | `all-traces` | 2 | 13 | Each successor identifier publishes at most once |
| `issued_nonzero` | `all-traces` | 1 | 1 | No publication leads to `'zero'` |
| `issued_outgoing_unique` | `all-traces` | 11 | 2 | Each state has at most one outgoing edge |
| `issued_edge_order` | `all-traces` | 8 | 2 | Connected edges follow each other in time |
| `authenticated_predecessor` | `all-traces` | 41 | 41 | An earlier publication of the same edge precedes every installation |
| `installed_nonzero` | `all-traces` | 1 | 1 | No installation leads to `'zero'` |
| `no_reinstall` | `all-traces` | 15 | 15 | Each state identifier installs at most once |
| `installed_predecessor` | `all-traces` | 5 | 5 | The predecessor of an installed edge is `'zero'` or an installed successor |
| `no_revisit` | `all-traces` | 2 | 2 | No installation returns to an earlier state |
| `honest_three` | `exists-trace` | 15 | 15 | Three successive installations with one shared content value exist |
| `issued_predecessor` | `all-traces` | 8 | 8 | The predecessor of a published edge is `'zero'` or a published successor |
| `prefix_predecessor` | `all-traces` | 2 | 2 | An installed edge has its published predecessor installed earlier |
| `one_issued_per_time` | `all-traces` | 2 | 2 | One time point carries at most one publication |
| `one_installed_per_time` | `all-traces` | 2 | 2 | One time point carries at most one installation |
| `issued_zero_first` | `all-traces` | 4 | 3 | No publication precedes the edge that leaves `'zero'` |
| `issued_step_cut` | `all-traces` | 9 | 9 | No publication falls strictly between two connected edges |
| `prefix_all_earlier` | `all-traces` | 17 | 17 | Coverage: every earlier published edge installs earlier |
| `prefix_order_exact` | `all-traces` | 12 | 12 | Order: installation order equals publication order |

### Proof strategy

The final inputs contain no stored proof. One run per theory selects all lemmas with `--prove`, `--heuristic=s`, `--bound=24` and the runtime options `-N1 -M600m`, under a supervisor limit of 59 seconds. The bound limits the depth of proof search. It limits neither the number of updates nor the length of a trace. A search that reached the bound with an open branch would leave an unfinished proof and no verified lemma.

The strategy splits the argument. The lemmas `issued_zero_first` and `issued_step_cut` constrain the publication side. Their proofs hide the reusable lemmas of the acceptance side with `hide_lemma`, so the search stays on publications. Coverage then follows by induction with the two cuts as reusable lemmas, and order follows from coverage and the uniqueness lemmas. No lemma relies on an unfinished lemma. Seven recorded attempts lead to the final inputs, and all seven close every selected lemma. Earlier attempts under tighter resource limits and packages that cover the issuer side only remain in `sources/` as history. The final proofs import none of them as facts.

### Coverage and order

For a full edge $`e=(p,a,b,c)`$, write $`I(e)@u`$ for its publication at time $`u`$ and $`V(e)@i`$ for its installation at time $`i`$. Let $`d`$ be any edge under the same key. The two central lemmas state

```math
G:\quad V(e)@i \land I(e)@u \land I(d)@v \land v<u \;\Longrightarrow\; \exists k<i:\ V(d)@k
```

```math
O:\quad V(e)@i \land V(d)@j \land I(e)@u \land I(d)@v \;\Longrightarrow\; (i<j \Longleftrightarrow u<v)
```

$`G`$ is `prefix_all_earlier` and $`O`$ is `prefix_order_exact`. Authentication supplies the matching earlier publication for every installation. Neither lemma demands installation of a published suffix.

### The prefix theorem

Fix a key $`p`$ and a finite trace. Let $`I=(e_1,\ldots,e_m)`$ be the publications in time order and $`V=(f_1,\ldots,f_k)`$ the installations in time order. The publisher lemmas establish a chain

```math
e_r=(p,x_{r-1},x_r,c_r),\qquad x_0=\mathit{zero},\qquad x_0,\ldots,x_m \text{ pairwise distinct}.
```

Existence and order of the chain follow from the uniqueness of published successors, from successors that differ from zero, from unique outgoing edges, from preceding incoming edges and from the time order of connected edges. A backward walk along predecessors terminates, because time strictly decreases in a finite trace. Each rule emits at most one publication or one installation, which gives the required condition on event multiplicity.

Let $`A`$ denote authentication of the full edge by a strictly earlier publication, $`P`$ the statement that the predecessor of an installed edge is zero or an earlier installed successor, and $`U`$ the uniqueness of the successor identifier of an installation. Tamarin proves all three. Under the chain and event conditions above,

```math
A\wedge P\wedge U \quad\Longleftrightarrow\quad 0\le k\le m \;\wedge\; \forall r\in\{1,\ldots,k\}:\ f_r=e_r \,\wedge\, t_I(r)<t_V(r),
```

where $`t_I(r)`$ is the publication time of $`e_r`$ and $`t_V(r)`$ the installation time of $`f_r`$.

*From left to right.* Induct on the number $`r`$ of installations that already match. Authentication gives a published edge $`e_q`$ for the next installation. Its predecessor is zero or an earlier installed successor $`x_h`$ with $`h\le r`$. Distinct chain vertices force $`q=h+1\le r+1`$. If $`q\le r`$, uniqueness of successors would identify two installation times, a contradiction. Hence $`q=r+1`$, and authentication supplies equal content and the earlier publication time.

*From right to left.* The timed prefix gives $`A`$ from edge equality and $`t_I(r)<t_V(r)`$. It gives $`P`$ from the predecessor chain and the installation at position $`r-1`$. It gives $`U`$ from distinct successors.

The right side is a timed complete prefix. Equal edges alone would not give the earlier publication that $`A`$ requires. The theorem is mathematics outside Tamarin. Tamarin proves the components $`A`$, $`P`$, $`U`$, $`G`$ and $`O`$ and no statement about a sequence data type.

The theorem permits an uninstalled suffix, so $`k=m`$ is no requirement. It states safety over finite traces. It promises no delivery, no selection of the newest release and no availability.

## S5 Cost of reproducing the analyses

### Recorded campaign

The recorded campaign of 4 November 2026 ran ProVerif 2.05, Tamarin 1.12.0 and Maude 3.5.1 on Linux with two logical processors. Tamarin used one execution thread and a heap limit of 900 MiB. The campaign holds 487 run records:

| Group | Invocations |
| --- | ---: |
| 14 baseline models, one initial run each | 14 |
| 14 baseline models, ten repetitions each | 140 |
| 33 generated ProVerif instances, ten repetitions each | 330 |
| Two extension theories | 2 |
| CLI harness | 1 |
| Total | 487 |

The 486 formal invocations use 49 distinct model files and yield 1,289 verdict rows. These numbers count invocations and rows. They count neither theorems nor attacks.

### What the time values mean

The recorded value `wall_s` is the elapsed time of the harness. The interval starts before the launch of the process and ends after the harness has read the complete output and extracted the verdicts. It therefore includes startup and the work of the harness. GNU time records the peak resident set size of the launched command separately. The ten repetitions are repeated launches inside one campaign. They are no independent replications. The summaries use the median and quartiles by the exclusive method. The campaign fixes neither processor affinity nor a cache protocol nor a random execution order, so the values support no controlled comparison of tool speed.

Table S5. Baseline models: median elapsed time and largest peak memory over ten launches.

| Model | Median | First quartile | Third quartile | Peak memory |
| --- | ---: | ---: | ---: | ---: |
| `oms_p1_strict.pv` | 10.0 ms | 9.2 ms | 10.5 ms | 10,164 KiB |
| `oms_p1_ignore_unsigned.pv` | 9.8 ms | 9.3 ms | 11.1 ms | 10,212 KiB |
| `oms_p1_ignore_unsigned_fixed.pv` | 10.8 ms | 9.2 ms | 11.9 ms | 10,304 KiB |
| `oms_p1_ignore_paths.pv` | 16.0 ms | 11.6 ms | 17.5 ms | 10,128 KiB |
| `oms_p2_identity.pv` | 8.0 ms | 7.8 ms | 8.9 ms | 9,988 KiB |
| `oms_p3_stateless.pv` | 7.8 ms | 7.6 ms | 8.1 ms | 9,860 KiB |
| `oms_p4_tlog.pv` | 8.7 ms | 7.8 ms | 10.0 ms | 9,984 KiB |
| `oms_p1_ignore_unsigned.spthy` | 0.720 s | 0.719 s | 0.736 s | 36,604 KiB |
| `oms_p1_inductive.spthy` | 3.731 s | 3.667 s | 3.793 s | 105,268 KiB |
| `oms_p3_base_final.spthy` | 0.618 s | 0.569 s | 0.621 s | 34,836 KiB |
| `oms_p3_ablA.spthy` | 0.619 s | 0.571 s | 0.621 s | 34,704 KiB |
| `oms_p3_ablB.spthy` | 0.920 s | 0.918 s | 0.923 s | 36,748 KiB |
| `oms_p3_fixed_final.spthy` | 0.920 s | 0.919 s | 0.922 s | 36,020 KiB |
| `oms_p4_tlog.spthy` | 0.518 s | 0.517 s | 0.521 s | 32,584 KiB |

The run of the inductive theory checks fifteen lemmas: fourteen verified, including reachability, and one expected counterexample. Its individual peak memory lies between 100,120 and 105,268 KiB over the ten launches.

### Generated instances of fixed size

Each generated instance encodes a manifest with a fixed number of entries as one tuple. It checks coverage and reachability of acceptance. It omits the consistency query of the strict baseline. Table S6 and Figure S1 show the median elapsed time.

Table S6. Generated ProVerif instances: median elapsed time in seconds over ten launches.

| Entries | Strict | Tolerant, loader reads the directory | Tolerant, loader follows the manifest |
| ---: | ---: | ---: | ---: |
| 2 | 0.010 | 0.010 | 0.011 |
| 3 | 0.011 | 0.010 | 0.014 |
| 4 | 0.016 | 0.017 | 0.017 |
| 5 | 0.011 | 0.017 | 0.012 |
| 6 | 0.012 | 0.020 | 0.017 |
| 7 | 0.019 | 0.019 | 0.020 |
| 8 | 0.020 | 0.035 | 0.035 |
| 9 | 0.067 | 0.067 | 0.066 |
| 10 | 0.268 | 0.267 | 0.267 |
| 11 | 2.426 | 2.476 | 2.426 |
| 12 | 27.379 | 27.365 | 27.405 |

![Figure S1. Elapsed time of the harness for generated ProVerif instances.](figures/fig-s1-generated-instance-cost.png)

Figure S1. Elapsed time of the harness for generated ProVerif instances. Points show the median, and bars show the first and third quartiles of ten launches.

The values describe these encodings, these two queries and these settings. Tuple size, conditions and events grow together, so the measurements isolate no internal cause. They support no asymptotic law and no claim about the best encoding. The inductive Tamarin theory solves a different task, so Figure S1 shows no Tamarin curve and no crossover. Independence of length in the inductive result is a statement about scope inside the abstraction. It is no evidence that one tool is faster or that the other cannot use induction. ProVerif 2.05 supports lemmas and induction as well.

The source of Table S5, Table S6 and Figure S1 is `sources/OMS-Reproduction-20261104/measurements.csv`. The script `qa.py` at the repository root recomputes every summary from the saved run records.

## S6 Author replays and audit of the saved evidence

The author repeated the analyses in separate stages after the recorded campaign. Each stage counts separately. Table S7 lists the stages and what each one supports. No stage is a replication by a third party, and no stage is a proof across tools.

Table S7. Replay stages.

| Stage | Unit and result | Evidence inspected | Limit |
| --- | --- | --- | --- |
| A | Two final chain theories, each with 20 `all-traces` lemmas and 1 `exists-trace` lemma closed | Proof, trace, output and record files with fixed input hashes | Replay by the author |
| B1 | The same 42 closures. Proof and trace hashes equal those of A | Raw outputs and environment record | Comparison of saved outputs |
| B1 check | 487 saved runs, 1,289 verdict rows and 47 measurement groups recomputed | Summaries recomputed from saved evidence | Inspection and no new run |
| B2 | 486 formal invocations. All 1,289 verdict rows match the baseline | Every new record and output compared with the baseline | Negative verdicts are intended findings |
| B3 formal | 22 task records with 195 verdict rows | Raw outputs, records, models and audit sources | Consistency of saved outputs |
| B3 implementation | 14 observations of the E series, 15 loader records and 10 file system cases | Scripts, logs, result files and fingerprint lists | No proof of an implementation |

### Stages A and B1

Both stages run each final theory with `--prove`, `--heuristic=s`, `--bound=24` and the runtime options `-N1 -M600m` under a supervisor limit of 59 seconds. No run ends in a timeout or with an exit status other than zero. Stage A records 4.200 s for the linked theory and 2.959 s for the successor theory. Stage B1 records 3.671 s and 2.571 s. These single values depend on the environment and compare nothing. Both stages ran on Linux under the Windows Subsystem for Linux 2 with glibc 2.39 and Python 3.14.6. The recorded tool hashes and input hashes agree between the stages. The records reside in `evidence/author-replay-20261107/inputs/OMS-A-results` and `evidence/author-replay-20261107/inputs/OMS-B1-results`.

### Stage B2

Stage B2 omits the CLI harness and replays 407 ProVerif and 79 Tamarin invocations. A fresh parse of all new outputs yields 1,289 rows that match the baseline in query, quantifier and verdict:

| Tool | Positive rows | Negative rows |
| --- | ---: | ---: |
| ProVerif | 308 true | 572 false |
| Tamarin | 341 verified | 68 falsified |

All 486 records report exit status zero and no timeout. The 572 false rows of ProVerif are no count of attacks. They combine false correspondence queries with false queries of the form `not event(...)`, and the second group shows reachability. The strict baseline, for example, records true coverage, true consistency and one false query for reachability. The sum of the recorded elapsed times is 875.117 s, the largest single value is 28.476 s and the largest peak memory is 359,068 KiB.

### Stage B3, formal part

The set contains 22 selected task records over nineteen distinct models. All input hashes and all 195 ordered verdict rows match the historical baseline. Every selected record reports exit status zero and no timeout. The rows comprise 140 verified Tamarin lemmas, of which 128 are `all-traces` and 12 `exists-trace`, 4 falsified lemmas, 42 incomplete analyses, 5 true ProVerif queries and 4 false ones. The outputs of unfinished proofs contain 214 occurrences of `sorry` in ten files. These occurrences map exactly to the 42 incomplete lemma rows. They mark open branches. The final theories of Section S4 accept none of them as a proved fact, and the input models contain none.

The set contains selected tasks without timeout only. An older inventory of 45 records comprised these 22 tasks, 15 timeouts, 4 exits with status 251, 2 version checks and 2 preliminary records.

Two bookkeeping discrepancies of earlier audits have known causes. The first helper script failed to match the verdict text `falsified - found trace`. It missed four counterexample rows and counted 191 rows where 195 exist. A later audit script treated every argument with a model suffix as a model, including the output argument `--output=.../proof.spthy`, and flagged twenty Tamarin records with a missing model file. The second version of that script ignores option arguments. An explicit path map and fresh hashes confirm that the real inputs exist and equal the fixed sources. Both reports and both scripts stay in the repository as history. The original working directories of the audit processes have no record, so reconstructed commands are no shell history.

### Stage B3, implementation part

The summary, the result table, the runner, the console log and twelve case logs agree on fourteen observations: seven acceptances and five rejections for E1a to E4d and two counts of zero for E5. The result table, the runner and the twelve case logs equal their archived counterparts byte for byte. Identical short messages also result from a repeated execution, so this equality neither proves nor refutes a new run.

The loader record matches the source hash that the summary cites. Compared with the archived record, one Python version string and 36 absolute command paths differ. Labels, outcomes, hashes of consumed bytes, token identifiers and guard results stay the same. The fifteen records are ten subprocess commands, three library loads and two guards. The ten commands are five verification calls, three signing calls and two OpenSSL calls. Three verification calls accept and two reject, as expected. The three loads return the token identifiers 2, 2 and 1, and the two guards block before loading. The console keeps three warnings about holes in the vocabulary index.

For the file system controls, the submitted result file equals the earlier one: completed status, ten cases and eleven parser guards inside one case. The lists that the controls recorded before and after contain 24 identical fingerprints: 23 implementation source files and one loader script. The 23 source bodies total 199,372 bytes and match the recorded fingerprints, with no missing and no extra path. This match establishes consistency of saved sources. It shows neither which modules the run imported nor the absence of changes outside the registered list.

## S7 Implementation observations in detail

### Experiments with the reference CLI

The experiments use `key` and `certificate` modes and need no network access. The harness is `sources/OMS-Reproduction-20261104/baseline/m6/run_m6.sh`. A key on the curve P-256 signs a model with three files as release v1, and release v2 changes the configuration. A test authority issues leaf certificates to `alice` and `mallory`. Each certificate carries a URI in the style of the Secure Production Identity Framework for Everyone: `spiffe://org.example/alice` or `spiffe://org.example/mallory`.

All thirteen groups match their predictions in the run of the recorded campaign. The groups comprise twelve experiments on acceptance and rejection and one inspection of log entries with two bundle observations. They are no thirteen attack reproductions. E1c, E2a, E3b and E4a show acceptance conditions with bundles that the tool generated. E5 only counts log entries. It reproduces no key theft and runs no monitor. The harness places extra code files and never executes them.

Table S8. Reading of the experiments.

| Experiment | What it shows | What it does not show |
| --- | --- | --- |
| E1b, E1d | The strict verifier rejects an extra file, and tolerance keeps the check of listed files | Coverage for every loader |
| E1c, E2a | The CLI accepts a model with an unlisted file under tolerance or under a signed exclusion | That any loader reads the file. The tokenizer fixture adds that step |
| E3b | The CLI accepts the old bundle again after the new one | An installation, a persistent high-water mark or a deployed rollback |
| E3c | The CLI rejects files of v1 with the bundle of v2 | A complete family of mix and match tests |
| E4a, E4c, E4d | Release v1.1.1 accepts a second identity under the same authority, and the commit with `--san-uri` rejects it while it accepts the expected identity | A comparison of one binary under two options |
| E4b | The CLI rejects a different verification key | Properties of certificate chains |
| E5 | Both generated bundles carry zero log entries | Detection of any event |

**Executable provenance of E4c and E4d.** The environment for E4c and E4d targets upstream commit `1cb0e75f`. The archived invocation of 4 November supports that configuration. The records of a later run on 6 November lack the value of `MS_MAIN` and a hash of the CLI, so those records do not bind the executable. The saved observations are consistent and open to inspection. They establish no fully bound provenance of a new execution. The inventory of E4 evidence matches all four selected files: the runner, the result table and the logs of E4c and E4d. The records reside in `evidence/e4-sources-20261108/`.

**Environment and oracle controls.** Normal signing and the controls E1a, E3a and E4d must succeed. A failure of a dependency or of an option counts as an infrastructure error and never as a successful rejection. The harness requires a verification failure message for every expected rejection.

### Loader and file system controls

The loader experiment uses Tokenizers 0.22.1 with local files, no download and no execution of custom code. Table S9 summarizes all controls.

Table S9. Controls that connect authentication to consumption. A and B are fixture contents with different tokenizer outputs.

| Control | Condition | Recorded outcome | Supported distinction |
| --- | --- | --- | --- |
| Unlisted or excluded tokenizer | Outside the signed resources, on a tolerated or excluded path | The CLI accepts and the tokenizer returns identifier 2. The membership guard blocks | Acceptance does not authenticate every consumed input |
| Listed tokenizer changed | The listed digest no longer matches | Verification rejects | Tolerance does not disable integrity of listed files |
| Path opened again | Verify A, then a scheduled overwrite, replacement or link change | Use through the path returns identifier 2 | A checked path name does not keep the checked bytes |
| Early bound snapshot | The same bytes match the digest from the verified payload | Use of the snapshot returns identifier 1 after the path changed | The fixture keeps the binding between authentication and use |
| Late snapshot | B read against the signed digest of A | The guard rejects the digest mismatch | Stable bytes alone are insufficient without the authenticated binding |
| Parser and shards | Narrow controls for malformed inputs and a shard fixture with an integer size | Eleven parser rejections and four adjacent ranges checked | Guard and parser checks do not prove a product parser or a shard table |

The prototype reads the whole file through an open call that follows no link at the last path component, so it rejects a symbolic link there. A narrow parser for authenticated metadata rejects eleven malformed inputs, including duplicate resources and duplicate keys. These guards do not exercise the parser of the product. A minimal shard fixture covers 251 bytes in four adjacent ranges and checks each range digest against the same snapshot before consumption. A shard digest or the root digest of the subject is no digest of a whole file. Automatic restoration of the shard size raises a `TypeError` from a floating point size. That error is a configuration error and no integrity rejection. The positive shard control uses an explicit integer size.

Equal hashes just before and just after a loader opens content B again do not establish equality with the earlier signed content A. The controls are deterministic. They show no hostile concurrent race, no safety against arbitrary path traversal and no durability after a crash.

### Sigstore bundles

Table S10. Archived Sigstore controls and the stage that rejects.

| Input or control | Observed stage | Supported claim and limit |
| --- | --- | --- |
| Unmodified bundle with the fixed expected identity and issuer | Verification succeeds | One complete verification path. No statement about service behavior |
| Wrong identity or wrong issuer | The policy check rejects | The expected origin differs from a valid certificate chain |
| Changed listed bytes | The digest check rejects | The authenticated statement stays bound to the checked input |
| All log entries removed | Structural parsing rejects | The verifier enforces the required structure. This control tests no cryptographic proof |
| Changed hash in the inclusion proof | Parsing passes and the cryptographic check rejects | One path of proof validation. No monitoring |
| Changed bytes of the signed entry timestamp or of the envelope signature, public fixture only | Parsing passes and the matching cryptographic check rejects | Selected signature checks. No theft detection |

The public fixture is an existing bundle from the upstream repository. Its expected identity and issuer come from its original test and not from the certificate under test. The procedure takes the trust configuration from the production Sigstore client and blocks network access during the verification of each case.

The author bundle has six archived cases: acceptance of the unmodified input, rejection of a wrong identity, rejection of a wrong issuer, rejection of changed listed bytes, structural rejection of missing log entries and rejection of a changed hash in the inclusion proof. The archived records label these cases S1 to S6, and these labels do not refer to the sections of this supplement. The repository withholds the author bundle, the matching model and the identity in its certificate. Substitute identities or edited bundles would not repeat the same tests, so a third party cannot rerun the six cases from this repository.

The saved output of the trust root update contains the warning `failed to verify root`, while the historical verification reports success with exit status zero. The redacted records explain neither the cause nor the complete path of trust validation. The warning therefore proves no compromise, and the records give no ground to dismiss it. The observations establish no direct search in the log, no completeness of monitoring, no current control of the account and no correctness of the certificate and log services.

### Supplementary local checks of release v1.1.1

Section IX of the chapter reports two tests that bound the reading of the results. The author ran them on 16 December 2026 with `model_signing` 1.1.1. They test no prediction of the models and do not count among the experiments E1a to E5. They are no formal result and no replication by a third party. The folder `local-checks-20261216/` holds the scripts, the record of the run of the author and the console output of a reference run, and its `README.md` gives the details.

Table S11. Supplementary local checks. Check A concerns the time of the certificate chain check. Check B concerns a subdirectory that neither the signer nor the verifier can list.

| Check and case | Condition | Recorded outcome | Reading |
| --- | --- | --- | --- |
| A `expired` | Leaf certificate valid from 1 to 11 January 2021 | Signing and verification succeed | Release v1.1.1 accepts a bundle with an expired leaf certificate |
| A `current` | Leaf certificate valid on the test date | Signing and verification succeed | Control |
| A `future` | Leaf certificate valid from 1 to 11 January 2035 | Signing and verification succeed | Release v1.1.1 accepts a bundle whose leaf certificate is not yet valid |
| A `before_ca` | Leaf certificate valid from 1 to 11 June 2019, before the validity period of its authority begins in 2020 | Verification rejects | The time of the chain check is the start of the validity period of the leaf certificate, when the authority is not yet valid |
| A `other_ca` | Leaf certificate from an authority that the verifier does not trust | Verification rejects | The trust anchor still decides |
| B `initial` | Subdirectory with mode 0111, signer and verifier without root rights | Signing and verification succeed. The manifest omits the file in the subdirectory | The default verifier accepts a model with a file that it cannot see |
| B `control` | Same model and same signature, subdirectory with mode 0755 | Verification rejects the extra file | The default verifier rejects the file once it can list the subdirectory, as in E1b |

**Check A.** Release v1.1.1 sets the time of the chain check to the start of the validity period of the leaf certificate, in lines 209 and 210 of `sign_certificate.py`. Expiry of the leaf certificate therefore sets no time limit on an old signature in that release, and a consumer cannot infer release order from this check of certificate validity. Pull request 664 changes the check (Section S1). Check A installs nothing and exercises no rollback, so it is no further experiment on W4.

**Check B.** Signing and verification in release v1.1.1 pass over a subdirectory that they cannot list. The condition differs from W1 and W2, because the verifier runs with its default behavior and the publisher excludes no path. The symbolic models give the verifier every delivered file, so the case lies outside the abstraction. Upstream pull request 652, commit `a8f6a4f` of 14 December 2026, raises an error instead. That change postdates the review date, so Section S1 does not list it. Check B loads nothing, executes nothing and adds no file after signing.

## S8 Scope of the evidence, access and remaining obligations

### Layers of evidence

Table S12. Layers of evidence and their scope. Separate theories form no single cumulative proof.

| Layer | Established scope | Boundary |
| --- | --- | --- |
| Baseline P1 | Manifest properties for two files in ProVerif and for any list length in Tamarin with fresh contents | No general reuse of content and no file system conformance |
| Additional P1 | Checked, validated and consumed bytes. Separate reuse theories for two entries with a signed release identifier | Twenty Tamarin lemmas with nineteen verified and one expected counterexample. The reuse result stops at two entries |
| P2 policies | Expected identity against chain only acceptance in both tools | The lifetime of the publisher key differs between the tools. No complete model of X.509 |
| Ablation for P3 | Four configurations with two releases | A selected comparison and no survey of all designs against rollback |
| Update chains | Linked and successor theories, each with 20 `all-traces` lemmas and 1 `exists-trace` lemma | One initialization and linear state. No replication by a third party |
| Prefix theorem | Tamarin lemmas for authentication, coverage and order plus mathematics outside the tool | No refinement proof and no durability proof |
| Observations | Twelve CLI decisions, one inspection of log entries, loader and file system fixtures, archived Sigstore controls | Selected paths and scheduled controls. No theorem about an implementation |
| Supplementary local checks | Seven verification results of release v1.1.1 in checks A and B | Local runs of the author outside the experiments E1a to E5. No prediction of a model, no rollback and no loading |

### What the repository contains and withholds

The repository keeps fixed inputs, raw records, verdicts, observations and scripts apart from the manuscript. The file `claim-evidence.csv` in this folder is the entry point for a reader of the chapter. The older index `claim-model-query-log-observation-limits.csv` at the repository root stays as historical evidence. An inventory with hashes at the root distinguishes original records from transformed or redacted copies.

The repository withholds signing secrets, authentication tokens, virtual environments, tool binaries, purchased literature and private bundle inputs that identify the author. It also withholds the console logs and the work directories of the run of the author for the two supplementary checks of S7, and `local-checks-20261216/author-run/run.json` records the hashes of those logs. A redacted log is no unchanged cryptographic fixture, and the summaries cannot verify the withheld bundles again. A new or synthetic fixture is a different experiment and does not repeat the six archived Sigstore cases of S7.

### What a reader can repeat

A formal replay is optional and writes to a new output directory. The root `README.md` gives the commands. Inspection and a planning run establish no proof again. The harness of the CLI experiments generates new local test keys. Verification of an existing authorized bundle differs from a new signature with an identity login. The evidence therefore supports inspection of the model results and a conditional replay. It does not support the repetition of every private observation with one command. The two supplementary checks of Section S7 run from their scripts with `model_signing` 1.1.1 and create new test keys and certificates on every run.

### Remaining obligations

- A proof that admits reuse of content at any list length.
- A specification of consumption after tolerant verification.
- A correspondence between the symbolic models and a concrete loader.
- Models of durable update state with crash, reset, forks and key rotation.
- A study of path normalization, symbolic links, adversarial shard tables and concurrent changes at the level of an implementation.
- A model of monitoring and of the behavior of trust services beyond an earlier log event.
- A replay by an independent party.
