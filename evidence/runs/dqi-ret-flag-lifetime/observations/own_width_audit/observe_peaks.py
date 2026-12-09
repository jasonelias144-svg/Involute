"""Observe allocation peaks without changing the actual A1 generator emission."""
from __future__ import annotations

import argparse
from collections import Counter
import functools
import importlib
import importlib.util
import inspect
import json
from pathlib import Path
import sys


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--output-dir', required=True)
    args = p.parse_args()
    root = Path(__file__).resolve().parent
    source = root / 'source'
    output = (root / args.output_dir).resolve()
    output.mkdir(parents=True, exist_ok=True)
    sys.path.insert(0, str(source))
    build = importlib.import_module('vqcc.build')
    bm = importlib.import_module('vqcc.dqi_bm_circuit')
    a0 = importlib.import_module('vqcc.dqi_a0')
    state = {'stage': 'setup', 'round': None}
    stage_peaks = {}
    peak_events = Counter()
    examples = {}
    original_alloc = build.Builder.alloc

    def snapshot(owner, new):
        frames = []
        frame = inspect.currentframe().f_back
        try:
            while frame:
                frames.append(frame)
                frame = frame.f_back
            round_frame = next(f for f in frames if f.f_code.co_name in ('forward_round', 'reverse_round'))
            tower_frame = next(f for f in frames if f.f_code.co_name == '__init__'
                               and f.f_code.co_filename.endswith('/gf_tower.py'))
            local = round_frame.f_locals
            L = local['L']
            groups = {
                'syndromes': [q for reg in L.S for q in reg],
                'sigma': [q for reg in L.sigma for q in reg],
                'tau': [q for reg in L.tau for q in reg],
                'counter': list(L.d),
                'stack': [q for dd, rr in L.stack for q in dd + rr],
            }
            for name in ('delta', 'alpha', 'inv'):
                groups[name] = list(local[name])
            for name in ('nz', 'rep', 'ret'):
                groups[name] = [local[name]]
            inverse = tower_frame.f_locals['self']
            for name in ('ac', 'N', 'Nc', 'N2', 'N2c', 'C3', 'Wr'):
                groups['inverse_' + name] = list(getattr(inverse, name))
            groups['product_ancilla'] = list(new)
            flat = [q for qs in groups.values() for q in qs]
            assert len(flat) == len(set(flat)) == len(owner.live) == 1829
            assert set(flat) == owner.live
            return {'stage': state['stage'], 'round': state['round'],
                    'group_sizes': {k: len(v) for k, v in groups.items()},
                    'groups': groups, 'exact_live_partition': True,
                    'allocation_call_chain': [f.f_code.co_name for f in frames[:8]]}
        finally:
            del frame
            frames.clear()

    def observe_alloc(self, n=1):
        result = original_alloc(self, n)
        # Small Builders are probes used by the generator's linear synthesis.
        if self.num_qubits >= 840:
            live = len(self.live)
            label = state['stage']
            stage_peaks[label] = max(stage_peaks.get(label, 0), live)
            if live >= 1829:
                assert live == 1829
                key = (label, state['round'])
                peak_events[key] += 1
                if label not in examples:
                    examples[label] = snapshot(self, result)
        return result

    build.Builder.alloc = observe_alloc

    for name in ('forward_round', 'reverse_round'):
        original = getattr(bm, name)
        def make_round(fn):
            @functools.wraps(fn)
            def wrapped(b, L, r, *a, **kw):
                previous = state['round']
                state['round'] = r
                try:
                    return fn(b, L, r, *a, **kw)
                finally:
                    state['round'] = previous
            return wrapped
        setattr(bm, name, make_round(original))

    for name in ('forward', 'normalise', 'omega', 'scan', 'unomega', 'unnormalise', 'reverse'):
        original = getattr(a0, name)
        def make_stage(fn, label):
            @functools.wraps(fn)
            def wrapped(*a, **kw):
                previous = state['stage']
                state['stage'] = label
                try:
                    return fn(*a, **kw)
                finally:
                    state['stage'] = previous
            return wrapped
        setattr(a0, name, make_stage(original, name))

    spec = importlib.util.spec_from_file_location('counter', source / 'tools/count_dqi_selected_cleanup.py')
    counter = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(counter)
    count_path = output / 'counts.json'
    sys.argv = [str(source / 'tools/count_dqi_selected_cleanup.py'), '--source-root', str(source),
                '--mode', 'full', '--output', str(count_path)]
    counter.main()
    counts = json.loads(count_path.read_text())
    prior = json.loads((source / 'evidence/runs/dqi-selected-cleanup/candidate_counts.json').read_text())
    for key in ('exact_kmx_sha256', 'gate_stream_sha256', 'body_instructions', 'toffoli_like_static',
                'allocated_width', 'referenced_width', 'peak_live_allocations'):
        assert counts[key] == prior[key], key
    assert set(examples) == {'forward', 'reverse'}
    assert {r for s, r in peak_events if s == 'forward'} == set(range(1, 71))
    assert {r for s, r in peak_events if s == 'reverse'} == set(range(1, 71))
    report = {
        'status': 'completed',
        'assertion_tested': 'Every allocation event in the full unchanged generator observed; all 1829-live peaks attributed to a live partition.',
        'full_stream_matches_published_PR87_receipt': True,
        'stage_peak_live_allocations': stage_peaks,
        'peak_event_count': sum(peak_events.values()),
        'peak_events_by_stage_and_round': [{'stage': s, 'round': r, 'events': v}
                                         for (s, r), v in sorted(peak_events.items())],
        'examples': examples,
        'non_claims': ['No production rewrite executed', 'No candidate resource count',
                       'No state simulation or official verifier', 'No portfolio improvement'],
    }
    (output / 'peak_report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k: report[k] for k in ('status', 'stage_peak_live_allocations', 'peak_event_count')}), flush=True)


if __name__ == '__main__':
    main()
