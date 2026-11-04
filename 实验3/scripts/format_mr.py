#!/usr/bin/env python3
"""Convert final MapReduce TSV to required (page,PR) lines, sorted by rank."""
import argparse
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument('input', type=Path)
p.add_argument('output', type=Path)
a = p.parse_args()
rows = []
for line in a.input.read_text(encoding='utf-8').splitlines():
    if line.strip():
        node, rank, _links = line.split('\t', 2)
        rows.append((node, float(rank)))
rows.sort(key=lambda x: (-x[1], x[0]))
a.output.parent.mkdir(parents=True, exist_ok=True)
a.output.write_text(''.join(f'({node},{rank:.10f})\n' for node, rank in rows), encoding='utf-8')
print(a.output.read_text(encoding='utf-8'), end='')
print(f'Total PageRank: {sum(r for _, r in rows):.12f}; pages: {len(rows)}')
