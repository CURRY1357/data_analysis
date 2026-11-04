#!/usr/bin/env python3
"""Read node<TAB>comma-separated outgoing nodes; initialize PageRank=1 per page."""
import argparse
from pathlib import Path


def prepare(src, dst, count_path):
    edges = {}
    for no, raw in enumerate(src.read_text(encoding='utf-8').splitlines(), 1):
        if not raw.strip():
            continue
        parts = raw.split('\t', 1)
        if len(parts) != 2 or not parts[0].strip():
            raise ValueError(f'Line {no}: expected PAGE<TAB>LINK1,LINK2,...')
        node = parts[0].strip()
        if node.startswith('!') or ',' in node or any(c.isspace() for c in node):
            raise ValueError(f'Line {no}: invalid page name {node!r}')
        if node in edges:
            raise ValueError(f'Line {no}: duplicate page {node}')
        links = tuple(dict.fromkeys(x.strip() for x in parts[1].split(',') if x.strip()))
        edges[node] = links
    nodes = set(edges)
    for targets in edges.values():
        nodes.update(targets)
    if not nodes:
        raise ValueError('empty graph')
    for node in nodes:
        if node.startswith('!') or ',' in node or any(c.isspace() for c in node):
            raise ValueError(f'invalid target page name: {node!r}')
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(''.join(f'{n}\t1\t{",".join(edges.get(n, ()))}\n' for n in sorted(nodes)), encoding='utf-8')
    count_path.write_text(f'{len(nodes)}\n', encoding='utf-8')
    print(f'Prepared {len(nodes)} nodes; {len(nodes) - len(edges)} target-only nodes; initial rank sum={len(nodes)}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--graph', type=Path, default=Path('data/graph.tsv'))
    parser.add_argument('--initial', type=Path, default=Path('data/initial.tsv'))
    parser.add_argument('--count', type=Path, default=Path('data/node_count.txt'))
    args = parser.parse_args()
    prepare(args.graph, args.initial, args.count)
