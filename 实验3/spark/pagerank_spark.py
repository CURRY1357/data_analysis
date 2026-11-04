#!/usr/bin/env python3
"""Exactly 10 PageRank iterations on Spark RDDs, preserving dangling-node mass."""
import argparse
from operator import add
from pyspark import SparkContext

DAMPING = 0.85


def parse_line(raw):
    line = raw.rstrip('\r\n')
    source, targets_str = line.split('\t', 1)
    targets = tuple(dict.fromkeys(x.strip() for x in targets_str.split(',') if x.strip()))
    return source.strip(), targets


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--input', required=True, help='HDFS URL to graph.tsv')
    p.add_argument('--output', required=True, help='Non-existent HDFS output directory')
    p.add_argument('--iterations', type=int, default=10)
    args = p.parse_args()
    sc = SparkContext.getOrCreate()
    sc.setLogLevel('WARN')
    raw_graph = sc.textFile(args.input).filter(lambda line: bool(line.strip())).map(parse_line).cache()
    # Include sink nodes that occur only among outgoing edges.
    all_nodes = raw_graph.flatMap(lambda pair: (pair[0],) + pair[1]).distinct()
    links = (all_nodes.map(lambda node: (node, ()))
             .leftOuterJoin(raw_graph)
             .mapValues(lambda pair: pair[1] if pair[1] is not None else ())
             .cache())
    n = links.count()
    if n == 0:
        raise ValueError('Graph cannot be empty')
    ranks = links.mapValues(lambda _: 1.0).cache()
    ranks.count()
    print(f'Page count = {n}, iterations = {args.iterations}')
    for i in range(args.iterations):
        joined = links.join(ranks)
        dangling = joined.filter(lambda pair: len(pair[1][0]) == 0).map(lambda pair: pair[1][1]).sum()
        contributions = (joined.flatMap(
            lambda pair: ((dst, pair[1][1] / len(pair[1][0])) for dst in pair[1][0])
        ).reduceByKey(add))
        base = 1.0 - DAMPING
        new_ranks = (links.leftOuterJoin(contributions).mapValues(
            lambda pair: base + DAMPING * ((pair[1] or 0.0) + dangling / n)
        ).cache())
        new_ranks.count()
        ranks.unpersist()
        ranks = new_ranks
        print(f'Finished iteration {i + 1}/{args.iterations}, dangling mass = {dangling:.9f}')
    output = (ranks.sortBy(lambda pair: (-pair[1], pair[0]), numPartitions=1)
              .map(lambda pair: f'({pair[0]},{pair[1]:.10f})'))
    output.saveAsTextFile(args.output)
    print('Final result:')
    for line in output.collect():
        print(line)
    print(f'Sum of ranks: {ranks.values().sum():.12f} (expected {n})')
    sc.stop()


if __name__ == '__main__':
    main()
