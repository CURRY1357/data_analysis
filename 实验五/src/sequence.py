"""Chronological holdout for next distinct product prediction."""
from collections import Counter, defaultdict
from functools import lru_cache


def sessions(db):
    prev = last = None
    seq = []
    for ip, ts, path, status in db.execute(
            'SELECT ip,ts,path,status FROM events ORDER BY ip,ts,rowid'):
        if ip != prev or ts-last > 1800:
            if len(seq) >= 2:
                yield start, last, seq
            start, seq = ts, []
        if path.startswith('/product/') and 200 <= status < 400:
            if not seq or seq[-1] != path:
                seq.append(path)
        prev, last = ip, ts
    if len(seq) >= 2:
        yield start, last, seq


def evaluate(db):
    lo, hi = db.execute('SELECT min(ts),max(ts) FROM events').fetchone()
    if lo is None:
        return None
    cut = lo + (hi-lo)*4//5
    freq = Counter()
    counts = defaultdict(Counter)
    ntrain = ntest = dropped = 0
    for start, end, seq in sessions(db):
        if end >= cut:
            dropped += int(start < cut)
            continue
        ntrain += 1
        freq.update(seq)
        for i in range(1, len(seq)):
            counts[(seq[i-1],)][seq[i]] += 1
            if i >= 2:
                counts[tuple(seq[i-2:i])][seq[i]] += 1
    if not freq:
        return None
    popular = sorted(freq, key=lambda x: (-freq[x], x))[:4]

    @lru_cache(maxsize=4096)
    def rank(context, depth):
        current = context[-1]
        levels = [counts.get(context[-k:]) for k in range(1, min(depth, len(context))+1)]
        pool = set(popular)
        for c in levels:
            if c:
                pool.update(c)
        pool.discard(current)
        denominator = total - freq[current]
        p = {x: freq[x]/denominator for x in pool}
        for c in levels:
            if c:
                n = sum(c.values())
                p = {x: (c[x]+10*p[x])/(n+10) for x in pool}
        return sorted(p, key=lambda x: (-p[x], x))[:3]

    total = sum(freq.values())
    rows = [dict(name=name, hit1=0, hit3=0, mrr=0.0)
            for name in ('热门榜','一阶马尔可夫','二阶插值')]
    samples = deep = 0
    for start, end, seq in sessions(db):
        if start < cut:
            continue
        ntest += 1
        for i, target in enumerate(seq[1:], 1):
            context = tuple(seq[max(0,i-2):i])
            samples += 1
            deep += int(len(context)==2 and context in counts)
            for depth, row in enumerate(rows):
                top = rank(context, depth)
                if target in top:
                    pos = top.index(target)+1
                    row['hit1'] += int(pos == 1)
                    row['hit3'] += 1
                    row['mrr'] += 1/pos
    if not samples:
        return None
    for row in rows:
        row['mrr'] /= samples
    return dict(cut=cut, train=ntrain, test=ntest, excluded=dropped,
                samples=samples, deep=deep, rows=rows)
