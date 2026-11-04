#!/usr/bin/env python3
"""Reducer for a one-reducer pedagogical streaming job; handles dangling nodes."""
import os
import sys

DANGLING_KEY = '!DANGLING'
N = int(os.environ['NODE_COUNT'])
DAMPING = 0.85
if N <= 0:
    raise ValueError('NODE_COUNT must be positive')
base = 1.0 - DAMPING  # rank initialized to 1 => total PR sum stays at N
mass = 0.0
current_node = None
incoming = 0.0
outlinks = ''
seen_structure = False


def emit():
    if current_node is None:
        return
    if not seen_structure:
        raise RuntimeError(f'Node {current_node} not in original graph; run prepare_graph.py')
    rank = base + DAMPING * (incoming + mass / N)
    sys.stdout.write(f'{current_node}\t{rank:.17g}\t{outlinks}\n')


for raw in sys.stdin:
    line = raw.rstrip('\r\n')
    if not line:
        continue
    key, payload = line.split('\t', 1)
    if key == DANGLING_KEY:
        if current_node is not None:
            raise RuntimeError('Dangling key must be sorted before page keys')
        mass += float(payload)
        continue
    if current_node != key:
        emit()
        current_node = key
        incoming = 0.0
        outlinks = ''
        seen_structure = False
    if payload.startswith('S|'):
        seen_structure = True
        outlinks = payload[2:]
    elif payload.startswith('C|'):
        incoming += float(payload[2:])
    else:
        raise ValueError(f'Invalid payload: {payload}')
emit()
