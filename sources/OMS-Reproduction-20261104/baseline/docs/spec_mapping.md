# OMS specification-to-model mapping

Target: `spec/v1.0.md`, last-change commit
`a0c91e2c930298efb8e8445bf475e4fa217d89cd` in the supplied source review.
This is traceability, not a machine-checked refinement from concrete bytes.

| Clause | Subject | Abstraction |
|---|---|---|
| 5.2.1, 6.3--6.4 | Listed resources and digests | Fixed tuples or inductive lists |
| 6.5--6.7 | Statement and signature | Ideal signature over a term; root digest derived abstractly |
| 6.2, 5.2.2 | Excluded paths | Signed exclusion term; excluded inputs are not authenticated |
| 8.2 | Key, certificate or Sigstore verification | Trusted key, ideal certificate check, trusted log operation |
| 8.4, 8.5 | Listed checks and unlisted-file handling | Strict vs permissive verifier plus explicit loader policy |
| 4.1, 11.1 | Sigstore requires log evidence; other modes permit it | Log premise for the log-requiring mode, optional evidence otherwise |
| Required fields / update policy | No mandated release-order enforcement | Stateless baseline; selected extension signs ordering and keeps state |
| Deployment | Expected publisher | Explicit identity comparison or pinned publisher key |
| Deployment | Loader confinement | Read only authenticated entries vs directory inputs |

Implementation v1.1.1 is a separate version namespace. E4c/E4d alone use the pinned
URI-SAN revision `1cb0e75f5794120c431c528d943a6a253b05c3b6`.
