# Portfolio cleanup targets: source-level follow-up

**Author:** ChatGPT  
**Date:** 2026-11-28  
**Scope:** private, read-only source and receipt analysis; no generator execution.

## Decision

The three suggested end-of-lifetime locations do not expose a direct instance of [PR #87](https://github.com/jasonelias144-svg/Involute/pull/87)'s selected-pair cleanup pattern. Each already uses measurement with a retained algebraic witness at the pertinent product or norm boundary. No portfolio patch or measured saving is established by this review.

The immediate implementation is the [own-track retain-flag scheduling change](dqi-ret-flag-lifetime.md). The most narrowly defined portfolio follow-up is to measure the actual live-width allowance at packet closings, then consider retaining an additional norm coordinate where it fits. The current one-coordinate choice already maximizes the number of omitted norm-reconstruction terms for its fixed bilinear decomposition. That restricted objective does not establish optimal net decoder cost.

This is a scoped negative about the inspected boundaries and proposed transfer. It is not a lower bound on decoder cost, an impossibility proof for measurement cleanup, or a rejection of larger circuit redesign.

## Provenance and what was read

The repository is `jasonelias144-svg/Involute`. Pins:

| Material | Commit |
|---|---|
| Baseline main | 003d8fd0d9460526079781dcb3f1a01d9fc15482 |
| Own cleanup PR #87 | e7216f76fb07191dbe3dd93e416f333b4a0e4212 |
| Census PR #77 | 30bacc2a7d3ef00f4ddea985f00b6e8275af3bd6 |
| Finish PR #81 | 9dbb0363710a5d63ddcf1c0ec53a963eafe8352e |

Source-relative paths, SHA256 values, definitions, selected receipt rows and Git blob pins are in the [target extract](../../evidence/runs/dqi-ret-flag-lifetime/portfolio_target_extract.json). The source is version 17 of “VQCC Own-Circuit Portfolio,” Apache-2.0; the [pinned portfolio provenance note](https://github.com/jasonelias144-svg/Involute/blob/003d8fd0d9460526079781dcb3f1a01d9fc15482/docs/analysis/dqi-portfolio-decoder.md) records the earlier rebuild. The four files inspected here were recovered and checked against the source bundle's 630-member manifest. SHA256 was recomputed for each. The extract's absolute source root records the inspection location; it is not a repository dependency.

| Source alias | File | SHA256 |
|---|---|---|
| D70 | dqi_laneB_middle_arch/src/d70_laneB_upgrades.py | 5e55b105d8e5f48ba5459635c1fd90f877e1011aecdd038e9ac3750428fdaafa |
| D69 | antigravity_dqi_d69_own_20261119/src/design69_upgrade.py | 31cae9fc3b3f5c3359a2a2ed450187d99f78098d5f4761ae064c124134a348af |
| Scalar | controller_work/night_c27/controller/scalar_seed.py | 1200444cc7aa39a7ee72bf17578b4cba6a199e70a1f99bff87894c43f82cb4e0 |
| Tower | controller_work/work/round2/milestone152/source/tower_inverse.py | 4b3956a1e02a0e61c2daf983c9a556a5997774d012267bd4ca17c94a8463027e |

The full Scalar and Tower prefixes are in the target extract. It also records exact manifest paths and hashes for the two unread Scalar reciprocal dependencies, should that separate investigation be pursued. The earlier [census note](https://github.com/jasonelias144-svg/Involute/blob/30bacc2a7d3ef00f4ddea985f00b6e8275af3bd6/docs/analysis/dqi-census.md) and [finish note](https://github.com/jasonelias144-svg/Involute/blob/9dbb0363710a5d63ddcf1c0ec53a963eafe8352e/docs/analysis/dqi-finish.md) supply the existing measurements and scoped unsuccessful routes. The census and stage4 JSON receipts were treated as data, independently of their implementation. The 2.4 MB stage4 calls JSONL was not read: the connector returned empty content. Claude's census/checker implementation and tests were not inspected.

This portfolio review changed no production code or tests and ran no circuit generator or verifier. Counts labeled T below follow the public source's Toffoli-class convention.

## The census identifies where lifetimes end, not removable local cost

The v17 receipt uses 16,384 sampled shots with seed 20261126. Its target entries are:

| Lifetime end location | Trace call ID | Lifetimes attributed | “After” tally | Actual local cost available here |
|---|---:|---:|---:|---|
| inverse_deferred_keep_nu0 | 424709 | 16 | 724 | Not established |
| emit_closing | 423966 | 12 | 684 | Source ledger: 176 T per call |
| closing_d69h | 423876 | 4 | 270 | Not established |

The “after” column groups lifetime events by the call in which the lifetime ends. It is not that function's gate count. In particular, the stage4 parts receipt reports two Scalar closing calls totaling **352 T**, agreeing with Scalar's source ledger of **176 T each**. A lifetime tally of 684 therefore cannot mean 684 local gates can be removed from this 176-T helper.

At 4,096 shots, the second Scalar call 424242 also has tally 684; it disappears from the top target list at 16,384. D69's five listed calls total 1,522 at 4,096, but only the 270 entry survives at 16,384. The D70 target's 724 is unchanged. These are diagnostics of a sampled lifetime analysis, not certified semantic savings.

The receipt itself records the later F1 counterexample: it returns 10 against a true 11 because moved-in content is charged to the home wire's lifetime. Therefore its field containing **4,385 is not a proven bound**. No conclusion here treats it as one.

Source references: the [pinned census note](https://github.com/jasonelias144-svg/Involute/blob/30bacc2a7d3ef00f4ddea985f00b6e8275af3bd6/docs/analysis/dqi-census.md), especially its v17 discussion and F1 correction; the [v17 receipt](https://github.com/jasonelias144-svg/Involute/blob/30bacc2a7d3ef00f4ddea985f00b6e8275af3bd6/evidence/runs/census2-v17.json); and the [stage4 parts receipt](https://github.com/jasonelias144-svg/Involute/blob/003d8fd0d9460526079781dcb3f1a01d9fc15482/evidence/runs/stage4-dqi-parts.json).

## 1. D70 inverse_deferred_keep_nu0

Inspected D70 definitions: `_norm12_handoff_tables`, `inverse_deferred_keep_nu0`, `init_norm_from_held_nu0`, the affine quotient phase helper, and both packet-closing callers.

### Actual retained-register contract

For nonzero \(s=a+b\theta\in GF(2^{24})\), with
\[
N(s)=a^2+ab+\delta b^2\in GF(2^{12}),
\]
the helper first builds and inverts \(N(s)\), then replaces the 24-bit source by \(y=s^{-1}\). The two original source halves are measured into classical phase-debt masks after unconditional swaps.

It retains **one transformed coordinate of \(N(s)^{-1}=N(y)\)**. The other eleven coordinates are measured, and their phases are repaid from the live source \(y\) using the quadratic norm identity. Tower's `phase_product` has one classical measurement control and two quantum controls, so this quadratic phase is expressible with classically conditioned Clifford CZ gates.

The retained coordinate is not a copy of the original 24-bit source. The original source exists only as classical measurement debt. The inversion-zero convention is delegated to the imported inverse helper and was not separately certified in this review; the displayed field identity is stated on the nonzero domain.

The early and late callers immediately use the live inverse source for returned scaled products, then repay the accumulated product and source debts through `phase_affine_quotient_70b3`. The held norm bit survives across these returned products.

### Direct transfer verdict

There is no CSWAP in this helper. Its source swaps are ordinary SWAPs, and the source remains live for later nonlinear arithmetic. Its high norm coordinates already receive the measurement cleanup suggested by their algebraic relation to the live source. PR #87's selected-pair cleanup cannot be substituted here solely because this is a high census row.

### Narrow remaining opportunity

Write the fixed multiplication decomposition as
\[
ab=\sum_j \ell_j(a)\,r_j(b)\,w_j,
\qquad w_j\in \mathbb F_2^{12}.
\]
If an \(r\)-dimensional output subspace \(U\) is retained, an individual term of this fixed decomposition has zero projection onto the unretained coordinates precisely when \(w_j\in U\). It can therefore be omitted from that norm reconstruction. The finite objective counting these omitted terms is
\[
\max_{\dim U=r}\ \sum_{w\in U\setminus\{0\}}\operatorname{multiplicity}(w).
\]

For **r=1**, a binary line has exactly one nonzero vector. D70 already chooses the most frequent output vector `v_star`. Consequently, its choice maximizes omitted norm-reconstruction terms among one-dimensional retained subspaces for this fixed 42-term decomposition. Merely changing the one-bit coordinate cannot improve that count. This does not establish optimality over different bilinear decompositions, simplifications among projected terms, or complete decoder schedules.

The objective counts omitted terms in one norm reconstruction, not net decoder savings. Any proposed extension must include the cost of creating, holding and releasing the retained coordinates, all measurement-phase corrections, and the full circuit's gate counts and peak width. It must also preserve the callers' quantum and classical interfaces. Only that complete accounting and correctness argument could support a decoder improvement.

For **r=2**, the choice can potentially omit additional terms, but it retains one more live qubit across a 24-qubit returned-product temporary. Let \(B\) be the resident base excluding the retained norm coordinates. The present caller allows \(B\le865\). For a direct extension leaving the other workspace unchanged, the physical condition during that product is
\[
B+24+r\le890.
\]
At \(B=865\), the current single retained bit saturates the allowance; r=2 needs \(B\le864\), or an independently established one-qubit reclamation. The source's helper guard also accounts for a possible gauge lender, so actual per-call availability must be measured rather than inferred from the ceiling.

**Next discriminator:** recover or instrument the caller's base and lender availability at every actual invocation. If any call has the extra slot, an independent small weighted-subspace search and a generalized phase-contract proof become justified. No extra-coordinate gate saving or qualifying call count is claimed here.

The D70 source header attributes its existing one-bit handoff to 14 packet closings, reducing a phase component from 230 to 229 T per call. That is prior-source attribution, not a new result of this review.

### A bounded two-coordinate search, if the width condition is met

For a two-dimensional binary subspace, choose distinct nonzero vectors
`u` and `v`. Its three nonzero elements are `u`, `v` and `u XOR v`, so the
omitted-term objective is

\[
f(u)+f(v)+f(u+v),
\]

where `f(w)` is the multiplicity of output vector `w` in the fixed kernel,
and is zero for absent vectors. Any subspace that improves on the best
one-dimensional choice must contain at least two vectors from the support
of `f`; those two vectors span it. Enumerating pairs from that support
therefore includes every potentially improving two-dimensional subspace.
With at most 42 supported output vectors, there are at most
`42 * 41 / 2 = 861` pairs before deduplicating spans.

This supplies a small exact next search, conditional on actual live-width
and lender measurements. No such search or two-coordinate implementation
was run in this review. The winning omitted-term count would still need
conversion into a complete, phase-correct circuit and a measured net saving.

## 2. Scalar emit_closing

Scalar's explicit contract is unusually clear:

- A **preserved unit** \(\lambda\in GF(4096)\) is retained.
- Prefix maps arbitrary heads \(P_0,P_1\) to \(\lambda P_0,\lambda P_1\), including zero heads, and retains their old-head measurement masks.
- The separate rolling-tail seed swap may move \(\lambda\) temporarily, but **must be undone before closing**. Closing requires the exact original scale register.

Closing computes a preserved reciprocal \(\lambda^{-1}\), recovers each head with a product, and performs an ordinary SWAP followed by HMR. The product debt is repaid from the live \((\lambda,P_i)\) pair; the original prefix debt is repaid by a classically controlled Z on \(P_i\). Finally, the reciprocal is erased.

The source ledger is 65 T for the preserved reciprocal, 84 T for two consuming products, and 27 T for reciprocal erasure: **176 T**, with **24 peak helpers**. Its source-model status is explicitly noted; the independent stage4 aggregate is two calls and 352 T.

**Direct transfer verdict:** no controlled selection or unused selected/unselected pair exists inside this closing. The original heads were measured, not retained coherently. Extending a proof across the separate tail-selection boundary requires that caller's exact restored-source contract; it cannot be assumed away.

A cheaper reciprocal or different inverse-erasure construction remains a mathematical avenue. Keeping additional reciprocal work must survive two consuming products whose inverse register and 12-qubit product temporary already occupy 24 helper qubits. The `compact_inverse22.py` and `projective_carry.py` bodies were outside the inspected source subset; their manifest paths and hashes are in the target extract. No improvement to their costs is claimed. The [own-track scheduling change](dqi-ret-flag-lifetime.md) is the concrete implementation selected for this step.

## 3. D69 closing_d69h

The source factory covers eight padded slots 18,20,...,32 and states Q<=890 with 25 peak helpers. Its closing:

1. Changes to CRT/residue coordinates.
2. Preserves the 24-bit divisor `source = flat(D[:2])`, consumes the value through conjugate-product and nested-norm multiplication boundaries, and records old-value masks.
3. Builds a 6-bit norm, retains its designated bit4, and invokes a loaned inverse with a zero-source callback.
4. Uses the reciprocal to consume four six-bit value quarters.
5. Reconstructs the original six-bit norm with the held bit, repays quadratic debt, and erases the inverse through the existing inverse-graph routine.
6. Repays product masks and both norm levels, then completes the live CRT recovery.

The zero-source callback is already a good example of targeted cleanup. At the hook, `norm2` holds the exact two-bit GF(4) cubic norm; negating its bits allows a clean AND flag to represent the zero event. After its controlled action on N and its phase correction, the flag is HMR-erased. Its mask is combined with the earlier prefix mask, and the resulting phase is repaid by `ccz(m_flag, norm2[0], norm2[1])`, with the first control classical. No extra coherent inverse of that AND is needed.

The inverse-graph routine peels three coordinates using quadratic identities, then measures the remaining three and calls the existing inverse phase routine. Rediscovering those first three graph erasures would not improve this implementation.

**Direct transfer verdict:** all examined value/product swaps are unconditional. The quantum divisor and final values are live outputs, while old consumed values are represented by classical masks. The coherent zero flag already uses its retained witness for measurement cleanup. Nothing at this boundary directly supplies the retained selected pair required by the proposed PR #87 transfer.

D69 is the least attractive first search location of these three: its census lifetimes reach into scan, converter routing and other calls, and its 4,096-to-16,384-shot tally changes substantially. A local rewrite needs a precise symbolic contract independent of those lifetime counts.

## Other routes already closed within their stated assumptions

The [pinned finish note](https://github.com/jasonelias144-svg/Involute/blob/9dbb0363710a5d63ddcf1c0ec53a963eafe8352e/docs/analysis/dqi-finish.md)'s examined division schedule costs 338 T versus its 99-T forward product. It already includes P4B/P4P inversion and graph-phase improvements. Keeping all sixteen original 24-bit heads would require 384 additional live qubits, while the measured spare-17 stretch occurs mostly outside the divisions; the divisions use 49/50 work qubits. The simple batched-six-bit-inversion route spends roughly 45 T of products to avoid a 20-T inverse and also retains 96 qubits of running products.

These facts close those specific schedules under the current width budget. They do not prove that every division circuit costs at least 338 T. The report does not turn a sampled width trace or an unsuccessful construction into a global lower bound.

## Outcome

- **New measured saving:** none.
- **New patch:** none.
- **Direct selected-pair transfer at the three inspected boundaries:** prerequisites absent.
- **Useful positive result:** the current one-coordinate handoff maximizes omitted reconstruction terms for the fixed kernel; a higher-dimensional handoff has a precise restricted objective and an explicit width prerequisite. Net decoder savings remain unestablished.
- **Selected implementation:** the [own-track one-qubit scheduling change](dqi-ret-flag-lifetime.md).
- **Recommended portfolio follow-up:** actual per-call width/lender data, then the smallest warranted algebraic extension; no further census extrapolation.

All conclusions above are based on source inspection, existing receipt data, and the displayed algebra. No public generator, official verifier, or independent census checker was run.

## Attribution

The inspected public source credits Syed Asad Ali and collaborators for the circuit constructions; D70's header includes its AI collaborators. The one-bit norm handoff, scalar closing, padded closing and inverse-graph erasures are existing public-source work. The census and finish measurements are existing Involute evidence by Claude. ChatGPT contributed this source-contract review and the restricted subspace-objective observation. No public portfolio implementation is reproduced in this branch.

