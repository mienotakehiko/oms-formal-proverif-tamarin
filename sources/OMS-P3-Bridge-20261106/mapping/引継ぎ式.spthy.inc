/* Candidate lemmas only. NOT a standalone theory. NOT parser/prover checked.
   Do not add these as restrictions. Keep the original rules unchanged.
   F1-F5 + event regularity give issuer invariant C on finite traces.
   C + A + P + U is equivalent to complete edge-prefix (external theorem).
   Existing O lemmas may be reused by exact name rather than duplicated.
*/

// F1: already issued_unique in O
lemma bridge_issued_target_unique:
 "All p a b c q d e #i #j. Issued(p,a,b,c)@i & Issued(q,d,b,e)@j ==> #i=#j"

// F2: already issued_nonzero in O
lemma bridge_issued_nonzero:
 "All p a b c #i. Issued(p,a,b,c)@i ==> not (b='zero')"

// F3: already issued_outgoing_unique in O
lemma bridge_issued_outgoing_unique:
 "All p a b c d e #i #j. Issued(p,a,b,c)@i & Issued(p,a,d,e)@j ==> #i=#j"

// F4: additional event-facing issuer connectivity candidate
lemma bridge_issued_predecessor:
 "All p a b c #i. Issued(p,a,b,c)@i ==> a='zero' | (Ex x d #j. Issued(p,x,a,d)@j & #j<#i)"

// F5: already issued_edge_order in O
lemma bridge_issued_edge_order:
 "All p a b c d e #i #j. Issued(p,a,b,c)@i & Issued(p,b,d,e)@j ==> #i<#j"

// A: already authenticated_predecessor in O
lemma bridge_authenticated_prior_issued:
 "All p a b c #i. Installed(p,a,b,c)@i ==> Ex #j. Issued(p,a,b,c)@j & #j<#i"

// P: already installed_predecessor in O
lemma bridge_installed_predecessor:
 "All p a b c #i. Installed(p,a,b,c)@i ==> a='zero' | (Ex x d #j. Installed(p,x,a,d)@j & #j<#i)"

// U: already no_reinstall in O. Establish independently of prefix.
lemma bridge_no_reinstall:
 "All p a b c d e #i #j. Installed(p,a,b,c)@i & Installed(p,d,b,e)@j ==> #i=#j"

// Derived N0; already installed_nonzero in O
lemma bridge_installed_nonzero:
 "All p a b c #i. Installed(p,a,b,c)@i ==> not (b='zero')"

// Derived NR; already no_revisit in O
lemma bridge_no_revisit:
 "All p a b c d e #i #j. Installed(p,a,b,c)@i & Installed(p,d,a,e)@j ==> #j<#i"

// Derived accepted outgoing uniqueness (event occurrence, not only value)
lemma bridge_accepted_outgoing_unique:
 "All p a b c d e #i #j. Installed(p,a,b,c)@i & Installed(p,a,d,e)@j ==> #i=#j"

// Value-level unique next/content; does not alone ban repeated acceptance
lemma bridge_accepted_next_unique:
 "All p a b c d e #i #j. Installed(p,a,b,c)@i & Installed(p,a,d,e)@j ==> b=d & c=e"

// Derived local accepted order, variable-renaming instance of NR
lemma bridge_accepted_edge_order:
 "All p a b c d e #i #j. Installed(p,a,b,c)@i & Installed(p,b,d,e)@j ==> #i<#j"

// Derived global strict order; NOT a substitute for P or complete prefix
lemma bridge_accepted_issue_order:
 "All p a b c d e f #i #j #u #v.
   Installed(p,a,b,c)@i & Installed(p,d,e,f)@j &
   Issued(p,a,b,c)@u & Issued(p,d,e,f)@v & #i<#j ==> #u<#v"

// Optional R0 event regularity (already structural for the current rules)
lemma bridge_one_issued_per_p_time:
 "All p a b c d e f #i. Issued(p,a,b,c)@i & Issued(p,d,e,f)@i ==> a=d & b=e & c=f"

lemma bridge_one_installed_per_p_time:
 "All p a b c d e f #i. Installed(p,a,b,c)@i & Installed(p,d,e,f)@i ==> a=d & b=e & c=f"

/* Review order:
   1. Preserve existing O proofs and exact input hash.
   2. Establish F4 from Pub origin only; no Installed lemma dependencies.
   3. Audit F1-F5, A, P, U dependencies; U must not depend on prefix.
   4. Optional derived accepted-order lemmas.
   5. Apply the external finite-trace theorem in 厳密証明.md.
   Proving these formulas is not a mechanically checked list-refinement.
*/
