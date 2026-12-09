"""Compare independently completed resource receipts; make no state claim."""
from __future__ import annotations
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--output', required=True)
    args = p.parse_args()
    root = Path(__file__).resolve().parent.parent
    cases = [
        ('main_width_only', 'full',
         'own_width_audit/baseline/evidence/runs/dqi-selected-cleanup/baseline_counts.json',
         'own_width_audit/counts_main_width/counts.json'),
        ('combined_relative_to_PR87', 'full',
         'own_width_audit/source/evidence/runs/dqi-selected-cleanup/candidate_counts.json',
         'own_width_audit/counts_combined/counts.json'),
        ('itoh_locator_only', 'locator',
         'own_width_audit/counts_itoh_locator_baseline/counts.json',
         'own_width_audit/counts_itoh_locator_width/counts.json'),
    ]
    comparisons = []
    receipts = {}
    for label, mode, bp, cp in cases:
        b = json.loads((root / bp).read_text())
        c = json.loads((root / cp).read_text())
        assert b['status'] == c['status'] == 'completed'
        assert b['mode'] == c['mode'] == mode
        expected = {'forward_rounds': list(range(1, 71)),
                    'reverse_rounds': list(range(70, 0, -1)),
                    'positions': list(range(4095)) if mode == 'full' else []}
        assert b['coverage'] == c['coverage'] == expected
        for key in ('counts', 'conditioned_counts', 'unconditioned_counts',
                    'body_instructions', 'header_instructions', 'kmx_lines',
                    'classical_bits', 'quantum_registers', 'classical_register_count',
                    'classical_interface_sha256', 'toffoli_like_static',
                    'toffoli_like_conditioned_static', 'toffoli_like_unconditioned_static'):
            assert b[key] == c[key], (label, key)
        for key in ('allocated_width', 'referenced_width', 'peak_live_allocations'):
            assert c[key] == b[key] - 1, (label, key)
        ratio = Fraction(c['allocated_width'] ** 2 * c['toffoli_like_static'],
                         b['allocated_width'] ** 2 * b['toffoli_like_static'])
        comparison = {
            'label': label, 'mode': mode,
            'baseline_receipt': bp, 'candidate_receipt': cp,
            'metrics': {key: {'baseline': b[key], 'candidate': c[key], 'delta': c[key] - b[key]}
                        for key in ('allocated_width', 'referenced_width', 'peak_live_allocations',
                                    'toffoli_like_static', 'body_instructions', 'classical_bits')},
            'opcode_counts': [{'opcode': op, 'baseline': b['counts'].get(op, 0),
                               'candidate': c['counts'].get(op, 0),
                               'delta': c['counts'].get(op, 0) - b['counts'].get(op, 0)}
                              for op in sorted(set(b['counts']) | set(c['counts']))],
            'conditioned_opcode_counts_equal': True,
            'unconditioned_opcode_counts_equal': True,
            'quantum_interface_equal': True, 'classical_interface_equal': True,
            'coverage_equal': True,
            'forward_rounds': 70, 'reverse_rounds': 70,
            'scan_positions': 4095 if mode == 'full' else 0,
            'exact_kmx_sha256': {'baseline': b['exact_kmx_sha256'], 'candidate': c['exact_kmx_sha256']},
            'fixed_R_Q_squared_T_ratio': {'numerator': ratio.numerator, 'denominator': ratio.denominator,
                                         'decimal': float(ratio), 'percent_reduction': float(100 * (1 - ratio))},
        }
        comparisons.append(comparison)
        for path in (bp, cp):
            receipts[path] = {'sha256': hashlib.sha256((root / path).read_bytes()).hexdigest()}
    bm = json.loads((root / cases[0][2]).read_text())
    combo = json.loads((root / cases[1][3]).read_text())
    ratio = Fraction(combo['allocated_width'] ** 2 * combo['toffoli_like_static'],
                     bm['allocated_width'] ** 2 * bm['toffoli_like_static'])
    manifests = {}
    sources = {}
    for name in ('main_width', 'combined', 'itoh_locator_baseline', 'itoh_locator_width',
                 'itoh_baseline', 'itoh_width'):
        path = 'own_width_audit/counts_' + name + '/manifest.json'
        manifest = json.loads((root / path).read_text())
        manifests[path] = {'sha256': hashlib.sha256((root / path).read_bytes()).hexdigest(),
                           'run': manifest['run'], 'checks': manifest['checks']}
        for entry in manifest['input_artifacts']:
            assert entry['sha256'] == entry['sha256_after']
            assert hashlib.sha256((root / entry['path']).read_bytes()).hexdigest() == entry['sha256']
            sources[entry['path']] = entry['sha256']
    report = {
        'status': 'completed',
        'comparisons': comparisons,
        'combined_relative_to_main': {
            'baseline_Q': bm['allocated_width'], 'candidate_Q': combo['allocated_width'],
            'baseline_T': bm['toffoli_like_static'], 'candidate_T': combo['toffoli_like_static'],
            'fixed_R_Q_squared_T_ratio': {'numerator': ratio.numerator, 'denominator': ratio.denominator,
                                         'decimal': float(ratio), 'percent_reduction': float(100 * (1 - ratio))}},
        'receipts': receipts, 'manifests': manifests, 'source_and_counter_sha256': sources,
        'limitations': [
            'Full Itoh–Tsujii attempts exhausted their 150-second CPU caps and establish no full count.',
            'The Itoh–Tsujii comparison is for the complete locator only, with zero scan positions.',
            'Resource counting does not prove state equivalence or supply official verifier results.',
            'Cost ratios hold at unchanged repetition factor; no observed score or portfolio improvement is claimed.'
        ],
    }
    output = root / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'status': report['status'], 'comparisons': len(comparisons),
                      'width_percent_reduction': comparisons[0]['fixed_R_Q_squared_T_ratio']['percent_reduction'],
                      'combined_percent_reduction': report['combined_relative_to_main']['fixed_R_Q_squared_T_ratio']['percent_reduction']}))


if __name__ == '__main__':
    main()
