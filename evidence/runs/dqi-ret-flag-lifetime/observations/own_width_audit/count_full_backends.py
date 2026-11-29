"""Count the unchanged A1 entry point with a bounded-memory append sink.

No circuit semantics or generator algorithms are replaced. Builder.lines is
replaced after Builder.__init__; it supports append and len, and deliberately
rejects iteration/slicing. All generators run normally. Source and dependency
hashes are recorded by the external computation runner.
"""
from __future__ import annotations

import argparse
from collections import Counter
import functools
import hashlib
import importlib
import json
from pathlib import Path
import platform
import sys
import time


class Stream:
    def __init__(self, owner):
        self.owner = owner
        self.counts = Counter()
        self.conditioned = Counter()
        self.unconditioned = Counter()
        self.n = 0
        self.depth = 0
        self.maximum_condition_depth = 0
        self.sha = hashlib.sha256()
        self.kmx_sha = hashlib.sha256()
        self.header = None
        self.header_lines = 0
        self.max_referenced_qubit = -1
        self.stage_hash = None

    def append(self, line):
        if not isinstance(line, str) or '\n' in line:
            raise ValueError('append requires one text instruction')
        if self.header is None:
            self.header = self.owner._head_lines()
            self.header_lines = len(self.header)
            for h in self.header:
                self.kmx_sha.update((h + '\n').encode())
                self._references(h)
        raw = (line + '\n').encode()
        self.sha.update(raw)
        self.kmx_sha.update(raw)
        if self.stage_hash is not None:
            self.stage_hash.update(raw)
        op = line.partition(' ')[0]
        self.counts[op] += 1
        self.n += 1
        if op == 'POP_CONDITION':
            self.depth -= 1
            if self.depth < 0:
                raise ValueError('unbalanced POP_CONDITION')
        elif op == 'PUSH_CONDITION':
            self.depth += 1
            self.maximum_condition_depth = max(self.maximum_condition_depth, self.depth)
        elif self.depth or ' if ' in line:
            self.conditioned[op] += 1
        else:
            self.unconditioned[op] += 1
        if self.max_referenced_qubit < self.owner.num_qubits - 1:
            self._references(line)

    def _references(self, line):
        for token in line.split():
            if token.startswith('q') and token[1:].isdigit():
                self.max_referenced_qubit = max(self.max_referenced_qubit, int(token[1:]))

    def __len__(self):
        return self.n

    def __iter__(self):
        raise RuntimeError('generator unexpectedly iterated retained instruction stream')

    def __getitem__(self, key):
        raise RuntimeError('generator unexpectedly indexed retained instruction stream')

    def finish(self):
        if self.depth:
            raise ValueError('unclosed classical condition')
        if self.owner._head_lines() != self.header:
            raise ValueError('register headers changed after emission began')
        return {
            'body_instructions': self.n,
            'header_instructions': self.header_lines,
            'kmx_lines': self.n + self.header_lines,
            'counts': dict(sorted(self.counts.items())),
            'conditioned_counts': dict(sorted(self.conditioned.items())),
            'unconditioned_counts': dict(sorted(self.unconditioned.items())),
            'toffoli_like_static': sum(self.counts[g] for g in ('CCX','CCZ','CSWAP')),
            'toffoli_like_conditioned_static': sum(self.conditioned[g] for g in ('CCX','CCZ','CSWAP')),
            'toffoli_like_unconditioned_static': sum(self.unconditioned[g] for g in ('CCX','CCZ','CSWAP')),
            'gate_stream_sha256': self.sha.hexdigest(),
            'exact_kmx_sha256': self.kmx_sha.hexdigest(),
            'max_referenced_qubit': self.max_referenced_qubit,
            'referenced_width': self.max_referenced_qubit + 1,
            'maximum_condition_depth': self.maximum_condition_depth,
        }


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--source-root', required=True)
    p.add_argument('--output', required=True)
    p.add_argument('--mode', choices=('full','locator'), default='full')
    p.add_argument('--method', choices=('tower','itoh-tsujii'), default='tower')
    args=p.parse_args()
    source=Path(args.source_root).resolve()
    out=Path(args.output)
    out.parent.mkdir(parents=True,exist_ok=True)
    started=time.monotonic()
    sys.path.insert(0,str(source))
    build=importlib.import_module('vqcc.build')
    original_init=build.Builder.__init__
    original_alloc=build.Builder.alloc
    instances=[]

    def tiny(builder):
        qs=builder.alloc(4)
        builder.register('probe',qs)
        builder.x(qs[0]);builder.ccx(qs[0],qs[1],qs[2])
        m=builder.hmr(qs[2]);builder.push(m)
        builder.cz(qs[0],qs[1]);builder.cswap(qs[0],qs[1],qs[3])
        builder.pop();builder.ccz(qs[0],qs[1],qs[3],cond=m)
        return builder
    expected=tiny(build.Builder())
    expected_text=expected.to_kmx()
    expected_counts=Counter(s.partition(' ')[0] for s in expected.lines)

    def init(self):
        original_init(self)
        self.lines=Stream(self)
        self.accounting_peak_live=0
        instances.append(self)

    def alloc(self,n=1):
        result=original_alloc(self,n)
        self.accounting_peak_live=max(self.accounting_peak_live,len(self.live))
        return result

    build.Builder.__init__=init
    build.Builder.alloc=alloc
    probe=tiny(build.Builder())
    got=probe.lines.finish()
    if got['exact_kmx_sha256']!=hashlib.sha256(expected_text.encode()).hexdigest():
        raise ValueError('stream hash differs from normal Builder.to_kmx')
    if got['counts']!=dict(expected_counts) or got['toffoli_like_static']!=3 or got['toffoli_like_conditioned_static']!=2:
        raise ValueError('stream count differs from hand-counted fixture')
    if got['referenced_width']!=4 or probe.accounting_peak_live!=4:
        raise ValueError('stream qubit count differs from fixture')
    print(json.dumps({'stream_self_check':'passed','kmx_lines':got['kmx_lines']}),flush=True)
    bm=importlib.import_module('vqcc.dqi_bm_circuit')
    scan=importlib.import_module('vqcc.dqi_scan')
    a0=importlib.import_module('vqcc.dqi_a0')
    a1=importlib.import_module('vqcc.dqi_a1')
    coverage={'forward_rounds':[],'reverse_rounds':[],'positions':[]}
    stages=[]

    def wrap_round(name, label):
        original=getattr(bm,name)
        @functools.wraps(original)
        def wrapped(b,L,r,*a,**kw):
            coverage[label].append(r)
            result=original(b,L,r,*a,**kw)
            if r % 10 == 0:
                print(json.dumps({'progress':label,'round':r,'body_instructions':len(b.lines),'elapsed':time.monotonic()-started}),flush=True)
            return result
        setattr(bm,name,wrapped)
    wrap_round('forward_round','forward_rounds')
    wrap_round('reverse_round','reverse_rounds')
    position_name='position_tower' if args.method=='tower' else 'position'
    original_position=getattr(scan,position_name)
    def position(b,j,*a,**kw):
        coverage['positions'].append(j)
        result=original_position(b,j,*a,**kw)
        if j % 512 == 0:
            print(json.dumps({'progress':'scan','position':j,'body_instructions':len(b.lines),'elapsed':time.monotonic()-started}),flush=True)
        return result
    setattr(scan,position_name,position)

    for name in ('forward','normalise','omega','scan','unomega','unnormalise','reverse'):
        original=getattr(a0,name)
        def make_wrapper(fn,label):
            @functools.wraps(fn)
            def wrapper(b,*a,**kw):
                before=b.lines.counts.copy(); start_n=len(b.lines)
                start=time.monotonic()
                if b.lines.stage_hash is not None: raise ValueError('nested stage')
                b.lines.stage_hash=hashlib.sha256()
                result=fn(b,*a,**kw)
                stage_sha=b.lines.stage_hash.hexdigest();b.lines.stage_hash=None
                delta=b.lines.counts-before
                stages.append({'stage':label,'instructions':len(b.lines)-start_n,'counts':dict(sorted(delta.items())),
                    'gate_stream_sha256':stage_sha,'seconds':time.monotonic()-start,'allocated_width_after':b.num_qubits,
                    'peak_live_after':b.accounting_peak_live,'classical_bits_after':b.num_bits})
                print(json.dumps({'stage_completed':label,**{k:stages[-1][k] for k in ('instructions','seconds','allocated_width_after')}}),flush=True)
                return result
            return wrapper
        setattr(a0,name,make_wrapper(original,name))

    record={'mode':args.mode,'method':args.method,'source_root':str(source),'software':{'python':platform.python_version()},
            'assertion_tested':'All instructions emitted by the exact selected A0/A1 generator are streamed and counted; no state simulation.'}
    try:
        if args.mode=='full':
            b=a0.build(positions=None,method=args.method)
        else:
            b=build.Builder();S=[b.alloc(12) for _ in range(70)]
            for i,reg in enumerate(S):b.register(f'S{i}',reg)
            L=bm.Layout.alloc(b,S,inverse=args.method)
            deferred=a0.forward(b,L)
            a0.reverse(b,L,deferred)
            b.x(L.sigma[0][0]);b.x(L.tau[0][0])
        expected_positions=list(range(4095)) if args.mode=='full' else []
        if coverage['forward_rounds'] != list(range(1,71)):raise ValueError('forward coverage differs')
        if coverage['reverse_rounds'] != list(range(70,0,-1)):raise ValueError('reverse coverage differs')
        if coverage['positions'] != expected_positions:raise ValueError('scan coverage differs')
        record.update({'status':'completed',**b.lines.finish(),'allocated_width':b.num_qubits,
            'peak_live_allocations':b.accounting_peak_live,'classical_bits':b.num_bits,
            'quantum_registers':[[n,list(q)] for n,q in b.registers],
            'classical_register_count':len(b.bit_registers),
            'classical_interface_sha256':hashlib.sha256(json.dumps(b.bit_registers,separators=(',',':')).encode()).hexdigest(),
            'coverage':coverage,'stages':stages,'builder_instances_including_linear_probes':len(instances),
            'imported_project_files':sorted(str(Path(m.__file__).resolve()) for n,m in sys.modules.items() if n=='vqcc' or n.startswith('vqcc.'))})
    except Exception as exc:
        record.update({'status':'failed','exception':repr(exc),'coverage':coverage,'stages':stages})
        if instances:
            record['partial_body_instructions']=max(len(b.lines) for b in instances)
        raise
    finally:
        record['elapsed_seconds']=time.monotonic()-started
        out.write_text(json.dumps(record,indent=2)+'\n')
    print(json.dumps({k:record[k] for k in ('status','body_instructions','toffoli_like_static','allocated_width','peak_live_allocations','classical_bits','elapsed_seconds')}),flush=True)


if __name__=='__main__':main()
