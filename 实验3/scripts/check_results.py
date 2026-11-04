#!/usr/bin/env python3
"""Verify MapReduce vs Spark after 10 iterations; both files contain (page,PR)."""
import argparse
from pathlib import Path


def load(p):
    rows = {}
    for line in p.read_text(encoding='utf-8').splitlines():
        if not line:
            continue
        name, rank = line.strip()[1:-1].rsplit(',', 1)
        if name in rows:
            raise ValueError(f'duplicate node {name}')
        rows[name] = float(rank)
    return rows

parser = argparse.ArgumentParser()
parser.add_argument('mr', type=Path)
parser.add_argument('spark', type=Path)
a = parser.parse_args()
x, y = load(a.mr), load(a.spark)
if x.keys() != y.keys():
    raise SystemExit(f'Node mismatch: MR only={x.keys()-y.keys()}, Spark only={y.keys()-x.keys()}')
diff = max(abs(x[k] - y[k]) for k in x)
print(f'Nodes: {len(x)}')
print(f'MR total: {sum(x.values()):.10f}')
print(f'Spark total: {sum(y.values()):.10f}')
print(f'Max |MR - Spark| = {diff:.10e}')
if diff > 1e-9:
    raise SystemExit('WARN: results differ by more than 1e-9')
print('PASS: consistent to at least 9 decimal places')
