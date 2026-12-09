# One-wire reduction by shortening the retain flag's lifetime

Source audit by ChatGPT, 2026-11-28. This note proposes a change; it does not
report a candidate implementation or candidate resource run.

## Source boundary

- Repository: `jasonelias144-svg/Involute`, private.
- Main: `003d8fd0d9460526079781dcb3f1a01d9fc15482`.
- Reviewed PR87 source: `e7216f76fb07191dbe3dd93e416f333b4a0e4212`.
- Exact source copies: `source/vqcc/`, with original-main copies of the two
  changed files under `baseline/vqcc/`.
- `all_source_blobs.json` records Git blob hashes and local SHA-256 hashes.

Main and PR87 differ only in the final selected-inverse cleanup, after the
round has finished using its selected multiplier. The sites discussed here
are identical. This scheduling change can therefore be proposed from main
independently of PR87, and is expected to compose with PR87.

## Exact observed allocation peaks

`observe_peaks.py` wraps allocation and stage-entry observation around the
existing complete stream counter. It does not change production source or
generator algorithms. The complete emitted KMX SHA-256 remains exactly
`baebf39c80e4030e9e56e9ebc9fa276268c36e435fe4eb0e0736c40e64ddff2d`, the
published PR87 candidate hash. All 70 forward rounds, 70 reverse rounds,
and 4,095 scan positions ran.

| Stage | Maximum allocated live quantum wires |
|---|---:|
| Setup | 1,750 |
| Forward | 1,829 |
| Normalise | 1,814 |
| Omega | 1,751 |
| Scan | 1,816 |
| Unomega | 1,751 |
| Unnormalise | 1,814 |
| Reverse | 1,829 |

There were 3,360 allocation events reaching 1,829 in the forward pass and
64,872 in reverse. Reverse keeps its open inverse live during the later
coefficient multiplications, which explains its larger event count.

The observer explicitly checked a disjoint partition of every live wire at
the first peak in each of these two stages:

| Register group | Wires |
|---|---:|
| Syndromes | 840 |
| Sigma | 432 |
| Tau | 432 |
| Counter | 8 |
| Two stack entries | 38 |
| Delta, alpha, inverse output | 36 |
| nz, rep, ret | 3 |
| Open tower intermediates | 39 |
| One product ancilla | 1 |
| Total | 1,829 |

The 39 tower wires are `ac` (12), `N` (6), `Nc` (6), `N2` (3), `N2c`
(3), `C3` (3), and `Wr` (6). The source holds the retain flag through the
whole interval in which these inverse intermediates and coefficient-product
ancillas coexist. The stage counts cover every allocation; the detailed
partition snapshots are two examples, not a separately recorded partition
at every peak event.

Run `run-001` completed in 53.657334 wall seconds under the predeclared
120-second wall, 100-second CPU, 2 GiB address-space, one-core/thread limits.
Its version-2 manifest validates with current inputs. See
`run-001/{peak_report.json,counts.json,manifest.json}` and `peak_contract.json`.

## Proposed edit: late creation in the forward round

In `forward_round`, `ret = b.and_(nz, sign)` is currently constructed before
`alpha`, the inverse computation, the controlled selections and the sigma
updates. Its first use is `_push(b, L, ret, delta, r)`.

Move the retain-flag allocation immediately before `_push`. Neither `nz`
nor `sign` is changed by the intervening work; the counter changes only
after `_push`. That work does not access `ret`. Thus the AND computation
commutes across the intervening circuit, including on entangled inputs.

The inverse is fully closed by `L.inverse_acc` before `_push`. Removing the
early live flag subtracts one wire at every forward inverse peak. After
the inverse closes, all 39 tower intermediates have gone, leaving ample
space for the late flag and the existing push/counter work.

## Proposed edit: early cleanup in the reverse round

Immediately after `_decrement`, the counter's conditional complement and
`_pop`, the original counter and stack have been restored. At this point
`ret` has finished all algorithmic uses. Its only remaining operations are:

1. The deferred Z correction `_fix(b, [ret], m['ret'])`.
2. The final measurement uncompute `b.unand(ret, nz, sign)`.

Move those two operations together to immediately after `_pop`, before
allocating `inv` and opening the second inverse. Remove the retain entry
from the later `_fix` loop and remove the later `unand(ret,...)`.

Do not simply erase `ret` and omit its deferred Z correction. That would
lose a phase from the forward measurement. The correction must move with
the erasure, in the stated order.

### Kraus-operator check

Write `x=nz`, `y=sign`, `t=ret`, and let `m` be the recorded forward
measurement outcome for `ret`. A Z correction under `m`, followed by the
ordinary measurement-uncompute with fresh result `u`, acts on basis labels
as

\[
E_{m,u}|x,y,t\rangle
=2^{-1/2}(-1)^{mt+u(t+xy)}|x,y,0\rangle.
\]

For the intended invariant `t=xy`, this is
`2^(-1/2) (-1)^(mxy) |x,y,0>`, preserving exactly the deferred phase that
the original schedule removes. The fresh outcome contributes no remaining
phase on that invariant.

The intervening inverse, selection, coefficient operations, inverse close,
and alpha erasure do not act on `t`, `x`, or `y`, apart from the existing
diagonal Z correction on `x`. Hence they commute with this erasure after
logical wire names are held fixed. The allocator may then reuse the reset
wire without adding a new wire.

The old `rep` cleanup needs explicit treatment because the code temporarily
flips `sign`. Treat its complete block together:

```
X(sign)
unand(rep, nz, sign)
X(sign)
```

For its measurement result `v` and input `p=rep`, that entire block has
Kraus action

\[
P_v|x,y,p\rangle
=2^{-1/2}(-1)^{v(p+x(1+y))}|x,y,0\rangle.
\]

It is diagonal on `x,y`, resets a different target, and therefore commutes
with `E_{m,u}` for each pair of outcomes. Moving the retain cleanup across
the complete block is valid. Moving it across only one of the two X gates
without changing its controls would not be the same argument.

These operator identities hold on arbitrary basis labels and extend by
linearity, including reference-entangled inputs. On the intended flags,
they also make uniformity and absence of an extra phase explicit. Neither
cleanup changes `nz` or the restored counter value.

## Expected cost and remaining gate

No gate is added or removed: the proposed edit reorders the retain AND,
its deferred Z, and its existing measurement-uncompute. Gate counts should
therefore stay unchanged, while the tower circuit's maximum width should
fall from 1,829 to 1,828. Every other observed stage peaks at 1,816 or below.

For fixed repetition factor and unchanged Toffoli count, the expected
Q-squared cost ratio is `(1828/1829)^2`. This is a prediction pending actual
candidate emission and circuit validation.

The same scheduling argument applies to the Itoh–Tsujii backend, whose
inverse has 21 more live intermediates. Its peak is expected to fall from
1,850 to 1,849. If the implementation is generic, resource snapshots for
both backends need updating after actual counts establish those widths.

Suggested implementation gate:

1. Apply the four scheduling edits on a branch from pinned main.
2. Independently verify the retained-control phase identity and the exact
   allocation/ownership boundaries.
3. Count the complete candidate generator and compare all opcode totals,
   coverage and quantum width; compare main and PR87 composition separately
   if both are presented as measured results.
4. Run the affected state/phase circuit tests, then the required full suite.
5. Keep official multiple-salt qualification and technical review separate.

This audit has not changed production, run a candidate, or established a
portfolio improvement. It has established the actual peak location and a
specific, composable scheduling transformation to test.
