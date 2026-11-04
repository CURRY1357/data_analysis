#!/usr/bin/env python3
"""Hadoop Streaming PageRank mapper. Output: node<TAB>(S|links or C|rank)."""
import sys

DANGLING_KEY = '!DANGLING'
for raw in sys.stdin:
    line = raw.rstrip('\r\n')
    if not line:
        continue
    fields = line.split('\t', 2)
    if len(fields) != 3:
        raise ValueError(f'Invalid input record: {line!r}')
    node, rank_str, out_str = fields
    rank = float(rank_str)
    targets = [x for x in out_str.split(',') if x]
    # Keep adjacency data for the next iteration, even for pages with no incoming links.
    print(f'{node}\tS|{out_str}')
    if targets:
        contrib = rank / len(targets)
        for dest in targets:
            print(f'{dest}\tC|{contrib:.17g}')
    else:
        # Sorts before normal node IDs, allowing the single reducer to know global mass.
        print(f'{DANGLING_KEY}\t{rank:.17g}')
