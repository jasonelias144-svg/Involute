# Evidence

The files behind the numbers in `docs/LEDGER.md`, moved here on 2026-11-24 from the
scratch space of the session that made them, which a cloud machine deletes when it is
reclaimed (`docs/paper/QUESTIONS.md`, "How the data is kept"). Large outputs, such as
circuit files and fitted arrays, stay on Kaggle; the ledger names the run.

Nothing here is competition data. Before a file was copied, account handles and one
embedded name notice were removed, so that the repository keeps no Kaggle usernames
and no names it does not need (`AGENTS.md`, `docs/RULES.md`). Each row gives the
SHA-256 of the original and of the copy here, and what was changed; anyone holding
an original can check that nothing else differs. Where nothing was changed, the two
hashes are equal.

The register's ideas are Gemini's; its statements, checks and proofs are ours.

| File | What | Original SHA-256 | This copy's SHA-256 | Changed |
|---|---|---|---|---|
| `audits/gemini-claims-register.md` | Our register of Gemini's `invsqrt` claims (2026-11-23) | `63ef729ad4c9e825aa1b9b3d097785913e2991c507d5f31694061a782e6b4ed7` | `63ef729ad4c9e825aa1b9b3d097785913e2991c507d5f31694061a782e6b4ed7` | none |
| `audits/lean/ComplementCarry.lean` | Lean proofs for register items 1 and 2 | `18ebcd0415ceb136ce3bb4d2afd190c1ca0f06e4315696dcf9be096224962736` | `18ebcd0415ceb136ce3bb4d2afd190c1ca0f06e4315696dcf9be096224962736` | none |
| `audits/lean/GeminiInvsqrt.lean` | Lean proofs for register items 5 to 7 | `ef73526f149cdaebb765b544088fe20a9073954e90a1aba8bb817bc32ffea8bb` | `ef73526f149cdaebb765b544088fe20a9073954e90a1aba8bb817bc32ffea8bb` | none |
| `audits/newton_feistel.py` | The exhaustive check for register item 3 | `bba9621438d7574d5dd1995b433bc4e5f2a82dd6a9b356d9c50fe8cc0dc94063` | `bba9621438d7574d5dd1995b433bc4e5f2a82dd6a9b356d9c50fe8cc0dc94063` | none |
| `fits/fit1-cpu.json` | `dfthcsos` fit 1 (CPU run): results | `24eace1295eb0981996ddde46adec23a39f815248151d4460d5eb86c818cf900` | `24eace1295eb0981996ddde46adec23a39f815248151d4460d5eb86c818cf900` | none |
| `fits/fit1.json` | `dfthcsos` fit 1 (GPU run): results | `b35001cfe87413d6e075f2389fb6e5f6ada1beb2b31d0d995ed03b69d22cdd7e` | `b35001cfe87413d6e075f2389fb6e5f6ada1beb2b31d0d995ed03b69d22cdd7e` | none |
| `fits/fit1b.json` | `dfthcsos` fit 1b: results | `99a762deb33bdd376b4fb87bf3a40884dd5638cc730ba9f29cac7134c813793a` | `2b55fba7141f211c56c48bfa6c3bc93fd2d9eba2847315e769d9c18c7932de5a` | our Kaggle account's handle replaced by `<our-account>` |
| `fits/fit1c.json` | `dfthcsos` fit 1c: results | `c3be5033ea23a53603868ebdaededbe10f040536b1c8ea3c41719b74594ad771` | `c3be5033ea23a53603868ebdaededbe10f040536b1c8ea3c41719b74594ad771` | none |
| `gates/01-sample-41abcd81.json` | Gate report of submission 1 (Kaggle ref 58769931): the competition's sample, the pipeline's test | `421475af3278911af82d7c6701e7747ec9fb1dbcee06a5643c6b365606487654` | `421475af3278911af82d7c6701e7747ec9fb1dbcee06a5643c6b365606487654` | none |
| `gates/02-invsqrt-v1-dad48895.json` | Gate report of submission 2 (58773128): our `invsqrt` v1 | `c48c107612ed7d8ffb008e9d70db56e731e567cd854fe86591a729d699980311` | `c48c107612ed7d8ffb008e9d70db56e731e567cd854fe86591a729d699980311` | none |
| `gates/03-invsqrt-v1.1-ee164b83.json` | Gate report of submission 3 (58774535): our `invsqrt` v1.1 | `f4add5001603eb287e1f7dd36dd2729f1e67a7e1ca031fa0b495136cf4b43d4c` | `f4add5001603eb287e1f7dd36dd2729f1e67a7e1ca031fa0b495136cf4b43d4c` | none |
| `gates/04-dqi-a0-db71a92f.json` | Gate report of submission 4 (58796787): our `dqi` design A0 | `aa5f8e90e03c2f1bcfe52cc085614cc49e2e79ee6125bada12ec1fa28f27475a` | `aa5f8e90e03c2f1bcfe52cc085614cc49e2e79ee6125bada12ec1fa28f27475a` | none |
| `gates/05-dqi-a1-f6d536e7.json` | Gate report of submission 5 (58797193): our `dqi` design A1 | `36ea95ad89e2d2efc4f457baeea584e8b2ee74de0e436d3e6d1a19d683d87d97` | `36ea95ad89e2d2efc4f457baeea584e8b2ee74de0e436d3e6d1a19d683d87d97` | none |
| `gates/06-dqi-a1.1-25176a6b.json` | Gate report of submission 6 (58801095): our `dqi` design A1.1 | `5f48362dead98cc3d942e4c900b2eacf0d18835ff3d22c2b9abb1bde949975e3` | `5f48362dead98cc3d942e4c900b2eacf0d18835ff3d22c2b9abb1bde949975e3` | none |
| `gates/07-portfolio-582d0acb.json` | Gate report of submission 7 (58825842): the public portfolio rebuilt from its generators | `4f11d7d7093b419713d6f57f601884a07f6476f704167d3a4acb163896f8abb5` | `4f11d7d7093b419713d6f57f601884a07f6476f704167d3a4acb163896f8abb5` | none |
| `gates/portfolio-run1-partial-c9621c6f.json` | Gate report of "Involute portfolio rebuild 1" (partial: `invsqrt` stopped at stage 17); not submitted | `bc84bf11b0b480c7d18d00d1165f38c33f608a42d883018ff10f5eee18e01e85` | `bc84bf11b0b480c7d18d00d1165f38c33f608a42d883018ff10f5eee18e01e85` | none |
| `runs/portfolio-rebuild-1.json` | Record of "Involute portfolio rebuild 1" | `2f1adb86407272128b5062e7c5f836632fa3f1124924a688c77c3630d72b67ee` | `eb212223ccd9b67d2d1bbe9fe845514db387f0dcd4006511acf5773ac2369f63` | the public dataset owner's Kaggle handle replaced by `<dataset-owner>`; the generator's embedded copyright and credits notice replaced by a placeholder |
| `runs/portfolio-rebuild-2-dqi-build.json` | The `dqi` generator's build record, run 2 | `fd33dbd18a8d571735015ac446e74eb224e28c2687639f6bb6969a775aa0aa82` | `fd33dbd18a8d571735015ac446e74eb224e28c2687639f6bb6969a775aa0aa82` | none |
| `runs/portfolio-rebuild-2-invsqrt-receipt.json` | The `invsqrt` generator's build receipt, run 2 | `9a253718c754d308bb37a5027944ff5e025f6755e88e539d81c00bdc9434d272` | `9a253718c754d308bb37a5027944ff5e025f6755e88e539d81c00bdc9434d272` | none |
| `runs/portfolio-rebuild-2.json` | Record of "Involute portfolio rebuild 2" (`complete: true`) | `4e63ec16025cdc04f2c839e46e5c2f3b0d79f9f18f0a3b6388e0930763e07096` | `6b21a16cd07043a01f3e7f14274d2a5fe135426f4b6e39ca6ea20aac9c1194b3` | the public dataset owner's Kaggle handle replaced by `<dataset-owner>`; the generator's embedded copyright and credits notice replaced by a placeholder |
