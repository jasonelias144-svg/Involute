"""Private CPU experiment. Run with the same three arguments as loader4."""
from .loader4 import check_transition, main
from vqcc import loader_selector


def measure(before, after):
    rows = [int.from_bytes(row.tobytes(), 'little') for row in before ^ after]
    n = max(1, (len(rows) - 1).bit_length())
    words = before.shape[1]
    plan, candidates = loader_selector.search(rows, n, words)
    circuit = loader_selector.emit(rows, n, words, tuple(plan['selector_bits']), plan['anchor'])
    count = sum(line.startswith('CCX ') for line in circuit.lines)
    if count != plan['toffolis'] or circuit.num_qubits > plan['qubit_bound']:
        raise ValueError('serialized circuit disagrees with selector price')
    check_transition(circuit.to_kmx(), circuit.num_qubits, before, after)
    return circuit, {'search': candidates, 'candidate': {
        **plan, 'qubits': circuit.num_qubits, 'kmx_sha256': circuit.kmx_sha256(),
        'rows_each_direction': len(rows), 'measurement_outcomes': ['zero', 'one', 'random']}}


if __name__ == '__main__':
    main(measure)
