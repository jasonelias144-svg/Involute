"""An exact checker for measure-out rewrites of small circuits, written by the fourth
independent re-review of the dqi census (Involute #77) and kept here for the tests.

Every gate here is a signed permutation of the basis states, so two circuits are equal iff
they agree, output and sign, on every basis input (work qubits start at 0). "MO z" measures z
out in the X basis with a phase fix (-1)^f, f being z's value then: on a basis state it acts
as "z := 0" in both outcomes. check() records f as a function of the inputs, and its algebraic
degree: degree 2 or less means the fix is Z and CZ gates on the inputs, so Clifford."""


def run_basis(gates, x, nin, nq):
    """Run gates on the basis input x (bits of q0..q(nin-1)); returns (bits, sign, fixes).
    fixes: list of (gate index, qubit, value) for each MO."""
    b = [(x >> i) & 1 for i in range(nin)] + [0] * (nq - nin)
    sign = 1
    fixes = []
    for k, g in enumerate(gates):
        p = g.split()
        q = [int(s[1:]) for s in p[1:]]
        op = p[0]
        if op == "X":
            b[q[0]] ^= 1
        elif op == "CX":
            b[q[1]] ^= b[q[0]]
        elif op == "CCX":
            b[q[2]] ^= b[q[0]] & b[q[1]]
        elif op == "SWAP":
            b[q[0]], b[q[1]] = b[q[1]], b[q[0]]
        elif op == "CSWAP":
            if b[q[0]]:
                b[q[1]], b[q[2]] = b[q[2]], b[q[1]]
        elif op == "Z":
            sign *= -1 if b[q[0]] else 1
        elif op == "CZ":
            sign *= -1 if b[q[0]] & b[q[1]] else 1
        elif op == "CCZ":
            sign *= -1 if b[q[0]] & b[q[1]] & b[q[2]] else 1
        elif op == "MO":
            fixes.append((k, q[0], b[q[0]]))
            b[q[0]] = 0
        else:
            raise ValueError(g)
    return b, sign, fixes


def anf_degree(values, nin):
    """Algebraic degree of a Boolean function given as a truth table over nin inputs."""
    a = list(values)
    for i in range(nin):
        for x in range(1 << nin):
            if x >> i & 1:
                a[x] ^= a[x ^ (1 << i)]
    return max((bin(x).count("1") for x in range(1 << nin) if a[x]), default=0)


def toffolis(gates):
    return sum(1 for g in gates if g.split()[0] in ("CCX", "CSWAP"))


def check(original, rewrite, nin=8, nq=40):
    """Is rewrite (with MO pseudo-gates) equal to original on every basis input, and is each
    measure-out's fix Clifford? Returns (equal, max fix degree, Toffolis saved)."""
    tables = {}
    for x in range(1 << nin):
        b0, s0, _ = run_basis(original, x, nin, nq)
        b1, s1, fx = run_basis(rewrite, x, nin, nq)
        if any(b0[nin:]):
            raise ValueError(f"original leaves work qubits dirty on input {x}")
        if b0 != b1 or s0 != s1:
            return False, None, None
        for k, qb, v in fx:
            tables.setdefault(k, [0] * (1 << nin))[x] = v
    deg = max((anf_degree(t, nin) for t in tables.values()), default=0)
    return True, deg, toffolis(original) - toffolis(rewrite)
