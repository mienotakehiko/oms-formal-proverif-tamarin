# Parties, assumptions and boundaries

The honest publisher signs model artifacts. The consumer comprises a verifier and a
loader; these are separate trust-boundary roles. A Dolev--Yao distribution adversary
can store, replay, replace and combine published artifacts, add files, and obtain a
certificate for its own identity from a shared CA. P4 explicitly allows publisher-key
disclosure; P2's Tamarin cross-check is conditional on no earlier key compromise.

Cryptography is ideal. Trust services are honest, and files remain stable between
verification and use. The analysis does not cover parser correctness, path
canonicalisation, symlinks, shard internals, filesystem races, verifier-host compromise
or benignness of content signed by an honest publisher.

## P1 inductive abstraction

`Rel_Add` creates a fresh content term per entry. Uniqueness helper lemmas rely on this
choice. Real releases may reuse identical contents; no general refinement permitting
such reuse has been supplied. Names are abstract public terms rather than a verified
unique-path filesystem. `Ver_Step` emits `Load` while walking an authenticated list;
final `Accept` occurs afterwards. The result concerns checked entries under this
event interpretation, not permission to execute content before full verification.
Concrete verify-then-load integration requires stable files and confinement to the
completed authenticated scope. Default and signed exclusions remain outside it.

The false `p1_coverage_ignore_unsigned_any_k` lemma exhibits a counterexample in a
length-unbounded theory; its historical name is not a theorem giving an attack for
each individual length. The supplied rules and lemma identifiers remain unchanged.

## Other properties

* P2 chain-only acceptance is unsafe relative to an expected publisher when the trust
  anchor also certifies another identity. An exclusive trust anchor is an alternative.
* P3 compares four two-release variants. The ordering/state combination succeeds in
  that comparison; arbitrary sequences and other update frameworks are not excluded.
* P4 is prior evidence for the accepted digest in an honest append-only log. Replaying
  old logged material can satisfy it. It does not observe theft without signing or
  prove monitoring completeness, authorisation classification, alerts or deadlines.

Signed ignore paths and unpinned certificate verification are ProVerif-only. Sigstore
CLI execution and later timestamping/configuration/filesystem changes are not tested.
