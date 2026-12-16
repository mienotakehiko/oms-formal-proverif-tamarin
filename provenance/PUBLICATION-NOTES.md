# Publication and evidence notes

## Editorial boundary

The root README, `chapter-supplement/` and this file provide maintained research guidance, including reproduction instructions, fixed versions, rights caveats and research limits. Historical navigation may refer to root `README-ja.md`, `docs/`, `REVIEW-BEFORE-PUBLISH.md` or `new-audit/`, which the current tree omits. Manuscript TeX/PDF remains outside the repository's scope; `chapter-supplement/` holds only the supplementary material that the chapter cites. Historical copy ledgers and the adapter diff describe earlier transformations, not byte identity for current editorial files; the adapter also contains a later comment-only correction, and the claim index points to this file.

`sources/` contains frozen received snapshots, including author-generated research inputs and external material; the directory name does not assert third-party authorship of every file. `evidence/` contains received replay and source records. Treat both as read-only provenance. Comments in those snapshots, generated proof/log text, legal notices, quotations and embedded historical records retain their received wording, including first-person language. Archived author-written README files and internal working documents also retain their wording for provenance and existing path/hash dependencies; they are not third-party originals merely because they reside in an archive. Current authored navigation and maintained code comments avoid standalone first-person plural pronouns, but the preserved material does not meet a repository-wide zero-occurrence rule. No editorial rule overrides a license notice or verbatim evidence.

`archive-evidence/` retains earlier inventories, QA, private handoff README files, disabled CI text and assembly utilities. `historical-not-authoritative/` retains superseded benchmarking/build recipes. Their references to absent files or old absolute roots describe historical scopes, not current dependencies. The earlier publication-selection ledger's reference to the removed review checklist now corresponds to the rights/source notes here and the root README. No old manifest serves as the current root integrity check.

## Implementation reproduction details

Baseline CLI observations use `sources/OMS-Reproduction-20261104/baseline/m6/run_m6.sh`; inspect and copy the fixture directory into an isolated work area before execution. Its dependencies include model-signing 1.1.1 and a separate E4c/E4d CLI selected through `MS_MAIN`, from commit `1cb0e75f5794120c431c528d943a6a253b05c3b6`. A normal 1.1.1 environment alone does not exercise those cases. Saved E4 observations do not establish the identity of the executable used in every late run.

For filesystem fixtures, copy `adapters/filesystem_runner.py` into a new work directory and inspect its arguments first:

```sh
python3 -B adapters/filesystem_runner.py --help
```

Set `OMS_RECORDED_SOURCE` to the absolute packaged `sources/OMS-Reproduction-20261104` directory (the parent containing `loader_experiment.py`), `OMS_AUDIT_ENV` to the model-signing 1.1.1 environment, `OMS_LOADER_PYTHON` to the Tokenizers 0.22.1 interpreter and `OMS_MODEL_SIGNING_SOURCE` to the installed package's source directory. Invoke the copied adapter with that audit environment's Python and a fresh `--run-id` such as `run-001`. The original deployment runner assumes historical absolute paths; do not execute it inside preserved evidence. Fresh local signing keys stay private. Inspect outputs individually rather than publishing a work directory wholesale.

Offline checks cover syntax, saved records, planning and mocked helper control flow only. They do not certify dynamic compatibility, fresh dependency builds, clean-OS setup, signing/verification, loader execution, OIDC, timing equivalence or cryptographic authenticity of historical processes. Submitted A/B replay outputs document recorded executions; inspecting them does not constitute a new execution. The six archived Sigstore cases, which the records label S1 to S6 (not the supplement sections), cannot complete from this tree alone; preserve that exclusion instead of supplying private fixtures.

The two supplementary local checks of 16 December 2026 reside in `chapter-supplement/local-checks-20261216/` with their scripts, the record of the run of the author and the console output of a reference run. A repetition installs packages and creates new test keys, so it is a new execution outside the offline checks. The console logs and the work directories of the run of the author stay outside this tree, and `author-run/run.json` records the hashes of those logs.

## Source acquisition and notices

The retained acquisition leads below identify recorded versions, not a guarantee of current availability or license terms. Check the matching source and applicable notices before use:

- model-signing 1.1.1: https://github.com/sigstore/model-transparency/tree/v1.1.1
- E4c/E4d: `git+https://github.com/sigstore/model-transparency@1cb0e75f5794120c431c528d943a6a253b05c3b6`
- DSSE specification: https://github.com/secure-systems-lab/dsse/blob/v1.0.0/protocol.md
- ProVerif 2.05: https://opam.ocaml.org/packages/proverif/proverif.2.05/
- Tamarin 1.12.0: https://github.com/tamarin-prover/tamarin-prover/releases/tag/1.12.0
- Maude 3.5.1: https://github.com/maude-lang/Maude/releases/tag/Maude3.5.1

The earlier selection excludes `sources/OMS-Completion-20261104/filesystem/source-excerpts.txt` because the handoff did not establish redistribution notices for those numbered implementation excerpts. Retained `source-line-map.csv`, source hashes and version records support matching-code acquisition; their references do not imply that the excerpt ships. Obtain any missing code outside evidence, compare recorded pins/hashes and inspect applicable license/NOTICE terms. Public accessibility alone does not establish redistribution permission.

The E4 snapshot's `THIRD-PARTY-ORIGIN.md` and neighboring origin/license records describe the separately received 23 implementation sources and the later notice acquisition. Preserve them and the legal text without stylistic edits. Inspect `provenance/fixture-decisions.json` for the synthetic public certificates/keys and withheld identity-bearing materials. The root `LICENSE` grants the MIT License for the material whose copyright the author holds, and the root `CITATION.cff` records the author, the affiliation and the ORCID identifier. The copyright notice names the author as an individual. The baseline MIT notice and the historical `CITATION.cff` remain frozen evidence; that citation records an older editorial version and does not identify a new release or DOI.

## Claim interpretation and related work

P1a concerns coverage of consumed inputs; P1b concerns correspondence to the same authenticated manifest. Load and Consume differ. Restricted fresh-content generation underlies arbitrary finite signed-list/visited-suffix results; the separate strict retained-byte model and fixed two-element reuse model do not yield a general arbitrary-length consumption/reuse theorem. The additional-read counterexample's 18 denotes trace steps, and a name/content-pair coverage failure need not mean an absent name. ProVerif ephemeral keys and Tamarin reusable keys do not model equivalent systems or complete OIDC/X.509 protocols. Existence lemmas and ProVerif false outcomes are not uniformly attack counts.

The revision record identifies the following as references checked for the revised manuscript. These retained citations do not constitute an independent bibliographic audit:

- Cheval, V., Moreira, J., Ryan, M.: Automatic verification of transparency protocols. EuroS&P (2023). [Recorded official bibliography](https://bblanche.gitlabpages.inria.fr/proverif/publications/ChevalMoreiraRyanEuroSnP23.html); extended version arXiv:2303.04500v2.
- Treitz, T., Künnemann, R.: Accountability in Certificate Transparency and Variants. [arXiv:2609.11552v1](https://arxiv.org/abs/2609.11552v1) (2026); the reference fixes v1.
- Nikitin, K., et al.: CHAINIAC: Proactive Software-Update Transparency via Collectively Signed Skipchains and Verified Builds. 26th USENIX Security Symposium, pp. 1271–1287 (2017). [Recorded official bibliography](https://www.usenix.org/conference/usenixsecurity17/technical-sessions/presentation/nikitin) and [recorded public text](https://ssl.engineering.nyu.edu/papers/nikitin_chainiac_usenixsec_2017.pdf).

The comparison distinguishes concrete Merkle verification/CT accountability from OMS's honest prior-log abstraction, and efficient history verification from a policy that actually installs every intermediate version. It asserts neither superiority nor first-ever novelty nor complete non-overlap. This repository does not recreate the manuscript bibliography or redistribute cited papers.

## Rights and remaining limits

The root `LICENSE` and `CITATION.cff` record the license and the affiliation that the author chose for this repository. The author holds the copyright as an individual, and the affiliation identifies the author without naming a further rights holder. Third-party notices keep their scope, and quoted text and tool output keep the terms of their sources. The heuristic scanner does not detect every encoded secret. Author bundles and real expected identity/issuer policies remain absent. These records identify no new public commit or DOI, and guarantee neither absence of plagiarism nor error-free grammar.
