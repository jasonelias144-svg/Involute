"""Build kickmix text circuits (.kmx) from Python: our own generator code.

Written by Claude for Involute. Every circuit we submit is built by code
in this repository (the competition's generator rule, docs/RULES.md), and
this module is its base: qubit allocation, gates, and the standard
gadgets, each tested exhaustively on small sizes with `vqcc.kmx`.

Gadgets:
- `and_` / `unand`: a temporary AND computed with one Toffoli and erased
  by measurement with a CZ fix-up (no Toffoli).
- `add`: b += a (mod 2^n) with n - 1 Toffolis, the temporary-AND adder of
  Gidney, "Halving the cost of quantum addition" (Quantum 2, 74, 2018).
- `sub`: b -= a, as the complement of (complement b) + a.
- `cadd` / `csub`: b += a (or -=) when c is 1: 2n - 1 Toffolis, n
  temporaries.
- `zero_flag`: a flag for "all these bits are 0".
- `div_first` / `div_step` and their inverses: signed-digit division by an
  odd divisor, one adder a step, with no digit stored: each step's sign
  is decoded from two bits of its result.
- `sqrt` / `unsqrt`: signed-digit integer square root in place, one adder
  a step.
- `qrom`: a table lookup by unary iteration (Babbush et al., "Encoding
  electronic spectra in quantum circuits with linear T complexity", 2018).
"""
from __future__ import annotations

from fractions import Fraction


class Builder:
    def __init__(self):
        self.lines: list[str] = []
        self.registers: list[tuple[str, list[int]]] = []
        self.num_qubits = 0
        self.free: list[int] = []
        self.num_bits = 0
        self.live: set[int] = set()
        self.bit_registers: list[tuple[str, list[int]]] = []
        self.free_bits: list[int] = []
        self.bit_log: list[int] | None = None

    # Allocation. Freed qubits must be 0. The simulators see only the end
    # state, so a qubit freed while set shows only if it ends set.
    def alloc(self, n: int = 1) -> list[int]:
        out = []
        for _ in range(n):
            if self.free:
                q = self.free.pop()
            else:
                q = self.num_qubits
                self.num_qubits += 1
            self.live.add(q)
            out.append(q)
        return out

    def release(self, qs) -> None:
        for q in qs:
            self.live.discard(q)
            self.free.append(q)

    def bit(self) -> int:
        """A classical bit: a recycled one if any (see `release_bits`), else
        a new one. While `bit_log` is a list, every bit handed out is
        appended to it. A recycled bit holds a stale value, not 0: write it
        (HMR, BIT_STORE0/1) before anything reads it."""
        if self.free_bits:
            k = self.free_bits.pop()
        else:
            k = self.num_bits
            self.num_bits += 1
        if self.bit_log is not None:
            self.bit_log.append(k)
        return k

    def release_bits(self, bits) -> None:
        """Hand bits back for reuse. Only bits no later instruction reads
        may be released: a reused bit is overwritten (HMR writes its
        outcome), so a stale value is never read."""
        self.free_bits.extend(bits)

    def register(self, name: str, qs: list[int]) -> None:
        self.registers.append((name, list(qs)))

    def classical_register(self, name: str, n: int) -> list[int]:
        """n fresh classical bits, declared as a named register (bit i
        first). Never recycled."""
        bits = [self.num_bits + i for i in range(n)]
        self.num_bits += n
        self.bit_registers.append((name, bits))
        return bits

    # Gates.
    def _emit(self, s: str, cond: int | None = None) -> None:
        self.lines.append(s if cond is None else f"{s} if b{cond}")

    def x(self, a, cond=None): self._emit(f"X q{a}", cond)
    def cx(self, a, b, cond=None): self._emit(f"CX q{a} q{b}", cond)
    def ccx(self, a, b, c, cond=None): self._emit(f"CCX q{a} q{b} q{c}", cond)
    def swap(self, a, b, cond=None): self._emit(f"SWAP q{a} q{b}", cond)
    def cswap(self, c, a, b, cond=None): self._emit(f"CSWAP q{c} q{a} q{b}", cond)
    def z(self, a, cond=None): self._emit(f"Z q{a}", cond)
    def cz(self, a, b, cond=None): self._emit(f"CZ q{a} q{b}", cond)
    def ccz(self, a, b, c, cond=None): self._emit(f"CCZ q{a} q{b} q{c}", cond)

    def z_pow(self, a, half_turns: Fraction, cond=None):
        """Phase of `half_turns` half turns on q=1, written exactly."""
        t = Fraction(half_turns) % 2
        if t == 0:
            return
        self._emit(f"Z_POW q{a} {_decimal(t)}", cond)

    def hmr(self, a) -> int:
        b = self.bit()
        self._emit(f"HMR q{a} b{b}")
        return b

    def bit_store0(self, k): self._emit(f"BIT_STORE0 b{k}")
    def bit_invert(self, k, cond=None): self._emit(f"BIT_INVERT b{k}", cond)

    def push(self, b): self._emit(f"PUSH_CONDITION if b{b}")
    def pop(self): self._emit("POP_CONDITION")

    # Gadgets.
    def and_(self, a: int, b: int) -> int:
        """t = a AND b in a fresh qubit (one Toffoli)."""
        [t] = self.alloc(1)
        self.ccx(a, b, t)
        return t

    def unand(self, t: int, a: int, b: int) -> None:
        """Erase t = a AND b by measurement: no Toffoli, a CZ fix-up."""
        m = self.hmr(t)
        self.push(m)
        self.cz(a, b)
        self.pop()
        self.release([t])

    def add(self, a: list[int], b: list[int]) -> None:
        """b += a (mod 2^n), little-endian, len(a) == len(b): n - 1 Toffolis."""
        n = len(b)
        assert len(a) == n and n >= 1
        if n == 1:
            self.cx(a[0], b[0])
            return
        c = [None] * n  # c[i] = carry into position i
        c[1] = self.and_(a[0], b[0])
        for i in range(1, n - 1):
            self.cx(c[i], a[i])
            self.cx(c[i], b[i])
            t = self.and_(a[i], b[i])
            self.cx(c[i], t)
            c[i + 1] = t
        # Top bit: no carry out.
        self.cx(a[n - 1], b[n - 1])
        self.cx(c[n - 1], b[n - 1])
        for i in range(n - 2, 0, -1):
            t = c[i + 1]
            self.cx(c[i], t)
            self.unand(t, a[i], b[i])
            self.cx(c[i], a[i])
            self.cx(a[i], b[i])
        self.unand(c[1], a[0], b[0])
        self.cx(a[0], b[0])

    def sub(self, a: list[int], b: list[int]) -> None:
        """b -= a (mod 2^n)."""
        for q in b:
            self.x(q)
        self.add(a, b)
        for q in b:
            self.x(q)

    def cadd(self, c: int, a: list[int], b: list[int]) -> None:
        """b += a if c (mod 2^n): the masked addend is built with n ANDs and
        erased by measurement."""
        masked = [self.and_(c, q) for q in a]
        self.add(masked, b)
        for t, q in zip(masked, a):
            self.unand(t, c, q)

    def csub(self, c: int, a: list[int], b: list[int]) -> None:
        """b -= a if c (mod 2^n)."""
        for q in b:
            self.x(q)
        self.cadd(c, a, b)
        for q in b:
            self.x(q)

    def zero_flag(self, bits: list[int], target: int) -> None:
        """target ^= [every bit is 0]: len(bits) - 1 Toffolis, the
        temporaries erased by measurement."""
        for q in bits:
            self.x(q)
        if len(bits) == 1:
            self.cx(bits[0], target)
        elif len(bits) == 2:
            self.ccx(bits[0], bits[1], target)
        else:
            chain = [self.and_(bits[0], bits[1])]
            for q in bits[2:-1]:
                chain.append(self.and_(chain[-1], q))
            self.ccx(chain[-1], bits[-1], target)
            for k in range(len(chain) - 1, 0, -1):
                self.unand(chain[k], chain[k - 1], bits[k + 1])
            self.unand(chain[0], bits[0], bits[1])
        for q in bits:
            self.x(q)

    # Signed-digit (non-restoring) division by an odd divisor D, w bits.
    # The remainder R has w + 2 qubits, two's complement, with
    # -D <= R < D, so its top two bits agree. Each step doubles R and adds
    # or subtracts D by R's sign: one adder, w + 1 Toffolis. With D odd,
    # every remainder after the first step is odd, and the sign each step
    # used is (R_new bit 1) XOR (D bit 1): no digit is stored, and each
    # step undoes itself from its result alone.
    def div_first(self, r: list[int], d: list[int], pads: list[int]) -> list[int]:
        """R_1 = 2 R_0 - D, for 0 <= R_0 < 2^w. Returns R's new order."""
        w = len(d)
        assert len(r) == w + 2 and len(pads) == 2
        r = [r[-1]] + r[:-1]  # double by relabelling (the top bit is 0)
        self.sub(d + pads, r)
        return r

    def undiv_first(self, r: list[int], d: list[int], pads: list[int]) -> list[int]:
        self.add(d + pads, r)
        return r[1:] + [r[0]]

    def div_step(self, r: list[int], d: list[int], pads: list[int],
                 angle: Fraction | None = None) -> list[int]:
        """R <- 2R - D if R >= 0, else 2R + D, for odd R. If `angle` is
        given, that many half turns are applied where R < 0 (the step's
        signed digit is -1). Returns R's new order.

        D must be odd (in v1 its lowest qubit holds the constant 1): with D
        even the sign is decoded wrongly in about half the cases."""
        w = len(d)
        assert len(r) == w + 2 and len(pads) == 2
        [c] = self.alloc(1)
        self.cx(r[w], c)  # c = 1 where R < 0
        if angle is not None:
            self.z_pow(c, angle)
        self.cx(r[w], r[w + 1])  # clear the copy of the sign on top
        r = [r[-1]] + r[:-1]  # 2R
        self.x(c)  # c = 1 where R >= 0: subtract, as ~(~2R + D)
        for q in r:
            self.cx(c, q)
        self.add(d + pads, r)
        for q in r:
            self.cx(c, q)
        self.x(c)
        self.cx(r[1], c)  # c = R_new[1] XOR D[1], so this clears it
        self.cx(d[1], c)
        self.release([c])
        return r

    def undiv_step(self, r: list[int], d: list[int], pads: list[int]) -> list[int]:
        """The inverse of `div_step` (rotations aside). D must be odd."""
        w = len(d)
        assert len(r) == w + 2 and len(pads) == 2
        [c] = self.alloc(1)
        self.cx(r[1], c)
        self.cx(d[1], c)  # c = 1 where the earlier R was negative
        self.x(c)
        for q in r:
            self.cx(c, q)
        self.sub(d + pads, r)
        for q in r:
            self.cx(c, q)
        self.x(c)
        r = r[1:] + [r[0]]  # halve (the lowest bit is 0)
        self.cx(r[w], r[w + 1])
        self.cx(r[w], c)  # c was the sign of this R
        self.release([c])
        return r

    # Signed-digit (non-restoring) integer square root, in place.
    def sqrt(self, reg: list[int], one: int, t1: int, pads: list[int]) -> tuple[list[int], list[int]]:
        """reg: 2n radicand qubits (LSB first) and 2 zero qubits on top.
        Afterwards reg holds the remainder (n + 2 bits, signed, at the
        bottom) and the root Q = isqrt(radicand) above it. Each step is one
        adder of width t + 4 (t + 3 Toffolis), its operand 4Q + 1 or 4Q + 3
        chosen by the root bit before. Returns (remainder, Q), LSB first.
        `one` holds 1; t1 and pads hold 0 and are left so."""
        n = (len(reg) - 2) // 2
        assert len(reg) == 2 * n + 2 and len(pads) == 2
        root: list[int] = []
        for t in range(n):
            lo = 2 * (n - 1 - t)
            v = reg[lo: lo + t + 4]
            self._sqrt_add(v, root, one, t1, pads, inverse=False)
            self.x(v[-1])  # the copy of the sign on top becomes the root bit
            root = [v[-1]] + root
        return reg[: n + 2], root

    def unsqrt(self, reg: list[int], one: int, t1: int, pads: list[int]) -> None:
        n = (len(reg) - 2) // 2
        root = reg[n + 2:]
        for t in range(n - 1, -1, -1):
            lo = 2 * (n - 1 - t)
            v = reg[lo: lo + t + 4]
            root = root[1:]
            self.x(v[-1])
            self._sqrt_add(v, root, one, t1, pads, inverse=True)

    def _sqrt_add(self, v, root, one, t1, pads, inverse):
        op = [one, t1] + root + pads
        assert len(op) == len(v)
        step = self.sub if inverse else self.add
        if not root:  # R = 0 counts as >= 0: subtract 1
            for q in v:
                self.x(q)
            step(op, v)
            for q in v:
                self.x(q)
            return
        prev = root[0]
        self.cx(prev, t1)
        self.x(t1)  # t1 = 1 when adding 4Q + 3
        for q in v:
            self.cx(prev, q)
        step(op, v)
        for q in v:
            self.cx(prev, q)
        self.x(t1)
        self.cx(prev, t1)

    def qrom(self, sel: list[int], table: list[int], outs: list[int]) -> None:
        """outs ^= table[address], for the address held in `sel` (LSB
        first), by unary iteration: one Toffoli per branching node of the
        address tree, the temporaries erased by measurement. Addresses at or
        beyond len(table) must not occur: their branches are left out."""
        def leaf(addr: int, ctrl: int | None) -> None:
            for j, q in enumerate(outs):
                if (table[addr] >> j) & 1:
                    if ctrl is None:
                        self.x(q)
                    else:
                        self.cx(ctrl, q)

        self.unary_iteration(sel, len(table), leaf)

    def unary_iteration(self, sel, size, leaf):
        """Call leaf(index, control) once per reachable index; None means unconditional.
        The callback must preserve the selector bits and the control.
        """
        n = len(sel)
        assert 1 <= size <= 1 << n
        if size == 1:
            leaf(0, None)
            return
        n = (size - 1).bit_length()
        bits = sel[:n][::-1]

        def rec(ctrl: int, level: int, base: int) -> None:
            if level == n:
                leaf(base, ctrl)
                return
            b, half = bits[level], 1 << (n - level - 1)
            if base + half >= size:  # no reachable address has this bit set
                rec(ctrl, level + 1, base)
                return
            self.x(b)
            t = self.and_(ctrl, b)  # ctrl and not b
            self.x(b)
            rec(t, level + 1, base)
            self.cx(ctrl, t)  # now ctrl and b
            rec(t, level + 1, base + half)
            self.unand(t, ctrl, b)

        top, half = bits[0], 1 << (n - 1)
        self.x(top)
        rec(top, 1, 0)  # the top bit itself (inverted) controls the lower half
        self.x(top)
        rec(top, 1, half)

    def kmx_pieces(self):
        """The text of `to_kmx` in pieces, for circuits too large to hold
        twice in memory: ''.join(kmx_pieces()) == to_kmx()."""
        head = self._head_lines()
        if not head and not self.lines:
            yield "\n"
        for piece in [head] + [self.lines[i:i + (1 << 20)] for i in range(0, len(self.lines), 1 << 20)]:
            if piece:
                yield "\n".join(piece) + "\n"

    def write_kmx(self, path: str) -> None:
        with open(path, "w") as f:
            for piece in self.kmx_pieces():
                f.write(piece)

    def kmx_sha256(self) -> str:
        """SHA-256 of the kmx text, computed without writing it."""
        import hashlib
        h = hashlib.sha256()
        for piece in self.kmx_pieces():
            h.update(piece.encode())
        return h.hexdigest()

    def _head_lines(self) -> list[str]:
        head = []
        for k, (name, qs) in enumerate(self.registers):
            head += [f"APPEND_TO_REGISTER q{q} r{k}" for q in qs]
            head.append(f'REGISTER r{k} "{name}"')
        for k, (name, bs) in enumerate(self.bit_registers, start=len(self.registers)):
            head += [f"APPEND_TO_REGISTER b{c} r{k}" for c in bs]
            head.append(f'REGISTER r{k} "{name}"')
        return head

    def to_kmx(self) -> str:
        return "\n".join(self._head_lines() + self.lines) + "\n"


def _decimal(t: Fraction) -> str:
    """An exact decimal for a dyadic fraction, always with a point and at
    least one digit after it: kickmix's parser requires an angle to match
    [-+]?[0-9]+\\.[0-9]+, so a half turn is written 1.0, not 1."""
    num, den = t.numerator, t.denominator
    assert den & (den - 1) == 0, "angles must be dyadic"
    k = den.bit_length() - 1
    if k == 0:
        return f"{num}.0"
    digits = str(abs(num) * 5**k).rjust(k + 1, "0")
    out = ("-" if num < 0 else "") + digits[:-k] + "." + digits[-k:]
    out = out.rstrip("0")
    return out + "0" if out.endswith(".") else out
