# Evidence

The files behind the numbers in `docs/LEDGER.md`, moved here on 2026-11-24 from the
scratch space of the session that made them, which a cloud machine deletes when it is
reclaimed (`docs/paper/QUESTIONS.md`, "How the data is kept"). Large outputs, such as
circuit files and fitted arrays, stay on Kaggle; the ledger names the run.

Nothing here is competition data. Thirty-three files are byte-identical to the originals.
In two (`runs/stage3-dqi-trace.json` and `runs/stage4-dqi-trace.json`), a long list was
replaced by its summary, as their rows say. Three (`runs/stage3-dqi-qubits.json`,
`runs/stage4-dqi-calls.jsonl` and `runs/stage4-dqi-parts.json`) are drawn from larger
outputs that stay on Kaggle, as their rows say. In three, account handles and one
embedded name notice were replaced by placeholders, so that the repository keeps no
Kaggle usernames and no names it does not need
(`AGENTS.md`, `docs/RULES.md`); nothing else in them was changed, and every JSON line
embedded in them still parses. The independent review of #37 compared those three with
their originals and found no other difference. Their originals' SHA-256 values are not
published here: an original that differs from its copy only by a handle would let
anyone confirm a guessed handle offline.

The register's ideas are Gemini's; its statements, checks and proofs are ours.

| File | What | SHA-256 of this copy | Changed from the original |
|---|---|---|---|
| `audits/gemini-claims-register.md` | Our register of Gemini's `invsqrt` claims (2026-11-23) | `63ef729ad4c9e825aa1b9b3d097785913e2991c507d5f31694061a782e6b4ed7` | none: byte-identical to the original |
| `audits/packet040-check.json` | Our check of ChatGPT's packet 040, the output of `tools/check_packet040.py` (2026-11-24) | `11ca4c81b86490244d0a765630e83fbdb8243df6a68f55b6be5034f67ff1efbe` | none: byte-identical to the original |
| `audits/packet041-check.json` | Our checks for ChatGPT's packet 041: the statevector simulation (`tools/check_packet041.py`) and the product's erasure phase (`tools/check_packet041_product.py`) (2026-11-24) | `4bb07ee259441b3eacda87b70cf9064a78a0dfd5184c9e21de9d3bd9caf4d044` | none: byte-identical to the original |
| `audits/packet042-check.json` | Our check of ChatGPT's packet 042, the output of `tools/check_packet042.py` (2026-11-24) | `da55b3f9c498f93c2e74734c1bc122cd062c2c605fa3706789dd15dc12c592ff` | none: byte-identical to the original |
| `audits/packet043-check.json` | Our check of ChatGPT's packet 043, the output of `tools/check_packet043.py` (2026-11-24) | `24657c7f1bb6cf14d8b8e30ef86fac16152e427c235d2316306b8d79112637c0` | none: byte-identical to the original |
| `audits/packet044-check.json` | Our check of ChatGPT's packet 044, the output of `tools/check_packet044.py` (2026-11-25) | `3184f68af89d77c8319830ead8b720215537b18b021bd46fbbc90465252eea8d` | none: byte-identical to the original |
| `audits/gemini-q1-check.json` | Our check of Gemini's answer to Question 1 of brief 2026-11-25 (2), the output of `tools/check_gemini_q1.py` (2026-11-25) | `ab6fe183e88b01275f4d61cd71adf4539f2d89e0e009ba5d02ef810215ff1b28` | none: byte-identical to the original |
| `audits/gemini-trace-check.json` | Our check of Gemini's theorem on the derivatives of Tr(βx⁻¹), answer (b) to brief 2026-11-25 (3); the output of `tools/check_gemini_trace.py` (2026-11-25) | `9302757a455cd4a7a96e5f382e44bc6642923dadb2f9eeada478887abaa4a342` | none: byte-identical to the original |
| `audits/packet045-check.json` | Our check of ChatGPT's packet 045, the output of `tools/check_packet045.py` (2026-11-25) | `f9c001d856173e49beffc78d5647079a7033fd1211d8312c9bf78a5a5577a67c` | none: byte-identical to the original |
| `audits/gemini-towers-check.json` | Our check of Gemini's theorem on inversion through towers of subfields, answer (a) to brief 2026-11-25 (4); the output of `tools/check_gemini_towers.py` (2026-11-25) | `4aec437450a49d1d57441a1f8d72d93878844116b61d009746b8c7be4a740323` | none: byte-identical to the original |
| `audits/shared-factor-search.txt` | Our flip-graph search for one factor in GF(8) times two (`tools/flip_shared_factor.py`): the commands and their results: nothing below 12; at GF(16) the search does not reach μ₂(4) = 9 (2026-11-25) | `c4d06fbff2f7c70d80dcceef94008d96a98a738249d5afed1b78d3c8bb6c0bf5` | none: byte-identical to the original |
| `audits/gemini-shared-check.json` | Our check of Gemini's theorem R(3, 2) = 12, answer (a) to brief 2026-11-25 (6): the forced code shape and an exhaustive search for length 11; the output of `tools/check_gemini_shared.py` (2026-11-25) | `30f076c26f0c974b6ded9e53cbe1de6fce434c3f74e2ac8a2961e7a3a8493aaf` | none: byte-identical to the original |
| `audits/gemini-gf16-check.json` | Our check of Gemini's theorem 17 ≤ R(4, 2) ≤ 18, answer (a) to brief 2026-11-25 (7): Lemma 1 on four real algorithms, Lemma 2 on every pair of forms, every shape of length 15 and 16, the barrier at 17, and the same overlap in GF(64); the output of `tools/check_gemini_gf16.py` (2026-11-25) | `cf4580e4296b24e6d85dadd75e6a19de10455c50d0cfb03e064f4710c72e3d2b` | none: byte-identical to the original |
| `audits/lean/ComplementCarry.lean` | Lean proofs for register items 1 and 2 | `18ebcd0415ceb136ce3bb4d2afd190c1ca0f06e4315696dcf9be096224962736` | none: byte-identical to the original |
| `audits/lean/GeminiInvsqrt.lean` | Lean proofs for register items 5 to 7 | `ef73526f149cdaebb765b544088fe20a9073954e90a1aba8bb817bc32ffea8bb` | none: byte-identical to the original |
| `audits/newton_feistel.py` | The exhaustive check for register item 3 | `bba9621438d7574d5dd1995b433bc4e5f2a82dd6a9b356d9c50fe8cc0dc94063` | none: byte-identical to the original |
| `fits/fit1-cpu.json` | `dfthcsos` fit 1 (CPU run): results | `24eace1295eb0981996ddde46adec23a39f815248151d4460d5eb86c818cf900` | none: byte-identical to the original |
| `fits/fit1.json` | `dfthcsos` fit 1 (GPU run): results | `b35001cfe87413d6e075f2389fb6e5f6ada1beb2b31d0d995ed03b69d22cdd7e` | none: byte-identical to the original |
| `fits/fit1b.json` | `dfthcsos` fit 1b: results | `2b55fba7141f211c56c48bfa6c3bc93fd2d9eba2847315e769d9c18c7932de5a` | our Kaggle account's handle replaced by `<our-account>` |
| `fits/fit1c.json` | `dfthcsos` fit 1c: results | `c3be5033ea23a53603868ebdaededbe10f040536b1c8ea3c41719b74594ad771` | none: byte-identical to the original |
| `gates/01-sample-41abcd81.json` | Gate report of submission 1 (Kaggle ref 58769931): the competition's sample, the pipeline's test | `421475af3278911af82d7c6701e7747ec9fb1dbcee06a5643c6b365606487654` | none: byte-identical to the original |
| `gates/02-invsqrt-v1-dad48895.json` | Gate report of submission 2 (58773128): our `invsqrt` v1 | `c48c107612ed7d8ffb008e9d70db56e731e567cd854fe86591a729d699980311` | none: byte-identical to the original |
| `gates/03-invsqrt-v1.1-ee164b83.json` | Gate report of submission 3 (58774535): our `invsqrt` v1.1 | `f4add5001603eb287e1f7dd36dd2729f1e67a7e1ca031fa0b495136cf4b43d4c` | none: byte-identical to the original |
| `gates/04-dqi-a0-db71a92f.json` | Gate report of submission 4 (58796787): our `dqi` design A0 | `aa5f8e90e03c2f1bcfe52cc085614cc49e2e79ee6125bada12ec1fa28f27475a` | none: byte-identical to the original |
| `gates/05-dqi-a1-f6d536e7.json` | Gate report of submission 5 (58797193): our `dqi` design A1 | `36ea95ad89e2d2efc4f457baeea584e8b2ee74de0e436d3e6d1a19d683d87d97` | none: byte-identical to the original |
| `gates/06-dqi-a1.1-25176a6b.json` | Gate report of submission 6 (58801095): our `dqi` design A1.1 | `5f48362dead98cc3d942e4c900b2eacf0d18835ff3d22c2b9abb1bde949975e3` | none: byte-identical to the original |
| `gates/07-portfolio-582d0acb.json` | Gate report of submission 7 (58825842): the public portfolio rebuilt from its generators | `4f11d7d7093b419713d6f57f601884a07f6476f704167d3a4acb163896f8abb5` | none: byte-identical to the original |
| `gates/portfolio-run1-partial-c9621c6f.json` | Gate report of "Involute portfolio rebuild 1" (partial: `invsqrt` stopped at stage 17); not submitted | `bc84bf11b0b480c7d18d00d1165f38c33f608a42d883018ff10f5eee18e01e85` | none: byte-identical to the original |
| `runs/portfolio-rebuild-1.json` | Record of "Involute portfolio rebuild 1" | `aad7522e6017add95ad6ad6537afe5d40a470c50cfe7cc6c8c1b557b1e6aa250` | the public dataset owner's Kaggle handle replaced by `<dataset-owner>`; the generator's embedded copyright and credits notice (one string value) replaced by a placeholder |
| `runs/portfolio-rebuild-2-dqi-build.json` | The `dqi` generator's build record, run 2 | `fd33dbd18a8d571735015ac446e74eb224e28c2687639f6bb6969a775aa0aa82` | none: byte-identical to the original |
| `runs/portfolio-rebuild-2-invsqrt-receipt.json` | The `invsqrt` generator's build receipt, run 2 | `9a253718c754d308bb37a5027944ff5e025f6755e88e539d81c00bdc9434d272` | none: byte-identical to the original |
| `runs/portfolio-rebuild-2.json` | Record of "Involute portfolio rebuild 2" (`complete: true`) | `6bac0189f4c13abb2af24027d62cfb80199ecab023c6afcd94b94e7961da17e1` | the public dataset owner's Kaggle handle replaced by `<dataset-owner>`; the generator's embedded copyright and credits notice (one string value) replaced by a placeholder |
| `runs/stage3-dqi-qubits.json` | Per-qubit use of the 50 qubits beyond the syndromes, by stage, from the run's `profile.npz` ("Involute stage 3 dqi trace") | `ed5cd342b6884ca69155077b77e33a08c2d1407fa1dc40937fe36ae6fa418b6d` | not a copy: drawn from `profile.npz` (2.0 MB, kept with the Kaggle run's output) |
| `runs/stage3-dqi-stage-events.jsonl` | The 14 stage lines of the portfolio's `dqi` generator, as our wrapper saw and tagged them ("Involute stage 3 dqi trace", 2026-11-24) | `d2c91031fd5055328e4fe3ccab2d73fa824f6e9a88ab2b8ac9c31701523b8f97` | none: byte-identical to the original |
| `runs/stage3-dqi-trace.json` | Record of "Involute stage 3 dqi trace": the identity checks and the Toffolis between stage lines (its field `conditioned` counts only Toffolis with an inline `if` guard, not those inside `PUSH_CONDITION` blocks) | `7e8bc3f4db8d462f1959e90446e41045bb7414c699525be32af15f10b6fdcef7` | the published circuit's register lists (4,165 registers, key `registers`) replaced by a one-line summary of them under the key `registers_summary`, checked against them by script, and a final newline added; nothing else changed |
| `runs/stage4-dqi-calls.jsonl` | 9,547 of the 120,900 calls of "Involute stage 4 dqi calls" (2026-11-24): every call that is at depth 0 or 1, or has any Toffoli, or carries a stage label (so calls down to depth 8 are kept), each with its Toffoli-like count and the running count at its entry and exit | `5b2bcccca3f73aefc32f4c7c2edf27548ae39e1fd666a45798fceb42cbf15001` | not a copy: reduced from the run's `calls_measured.jsonl` (26 MB), with the running counts taken from its `profile.json` (both kept with the Kaggle run's output), by `tools/stage4_parts.py reduce` |
| `runs/stage4-dqi-parts.json` | The decoder's parts at function boundaries, the key equation's pieces and untagged work, its 15 extraction groups, its 33 synthesis nodes, the single pieces the stage note cites (pair queries, packets, field products, the converter's core), and where qubits 840 to 889 are first and last used | `b1d416e900ebcebfea98099ed21b1c28b1b228563dd0b6b5ff0fcc3ad200588d` | not a copy: computed by `tools/stage4_parts.py parts` from `runs/stage4-dqi-calls.jsonl` (all but the qubit section, which needs the run's `profile.json` and `profile.npz`, kept with the Kaggle run's output) |
| `runs/stage4-dqi-stage-events.jsonl` | The 14 stage lines of the portfolio's `dqi` generator, as the stage-4 wrapper saw and tagged them ("Involute stage 4 dqi calls", 2026-11-24) | `a3db937cddc9a4ea0669f531efb5f1bd218d0903971b32deba57ef1359673cd6` | none: byte-identical to the original |
| `runs/stage4-dqi-trace.json` | Record of "Involute stage 4 dqi calls": the identity checks, the segments between stage lines, the call counts and the full emit's ten pieces | `ae06e174b44a3efeeb53e2406ccbf371e742e3c0914419963855f3f0f928bbbc` | the published circuit's register lists (key `registers`) replaced by the same one-line summary as in stage 3, under the key `registers_summary`, checked against them by script, and a final newline added; nothing else changed |
| `runs/stage6-price.json` | Kaggle run "Involute stage 6 price 2": our compile's cost for each of the portfolio's 15 `dfthcsos` loaders at 8 and 7 bits, and on random words (metrics only) | `d3d793907774b48b9ed5d35adc8bed3d4365f40675937a067c180a213cb9cafc` | none: byte-identical to the original |
| `runs/stage6-bits.json` | `tools/stage6_bits.py` on the portfolio's two `dfthcsos` tables (hashes recorded): normal-form terms per bit, the bit 6 and 7 relation, loaders with bits randomised, every loader priced by the verifier's contract | `a6726271885133f938fba0a65e937e4a45bb3b3a59efb7d2bd968061c4b1eb38` | none: byte-identical to the original |
