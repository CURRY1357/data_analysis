#!/usr/bin/env python3
"""Produce a reproducible, fictional web access log for the course experiment."""
from __future__ import annotations
import argparse
import gzip
import io
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

TZ = timezone(timedelta(hours=8))
MONTHS = ('Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec')
UAS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36 Edg/126.0.0.0',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 13_6) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15',
    'Mozilla/5.0 (X11; Linux x86_64; rv:125.0) Gecko/20100101 Firefox/125.0',
    'Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1',
    'Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Mobile Safari/537.36',
]
CATALOG = [
    ('phone', 'phone-case', 'charger', 30),
    ('laptop', 'mouse', 'laptop-bag', 24),
    ('camera', 'sd-card', 'camera-bag', 19),
    ('speaker', 'smart-bulb', 'charger', 15),
    ('headphones', 'charger', 'phone-case', 12),
]


def generate(output: Path, sessions: int, seed: int, days: int) -> int:
    rng = random.Random(seed)
    start = datetime(2026, 12, 1, tzinfo=TZ)
    hours = [1, 1, 1, 1, 1, 2, 4, 8, 12, 15, 19, 24, 23, 21, 19, 20, 21, 23, 28, 35, 40, 36, 25, 11]
    ips = [f'{a}.{b}.{c}.{n}' for (a, b, c) in [(192, 0, 2), (198, 51, 100), (203, 0, 113)] for n in range(1, 201)]
    agents = {ip: rng.choices(UAS, weights=[30, 12, 14, 10, 16, 18])[0] for ip in ips}
    events = []
    for _ in range(sessions):
        ip = rng.choice(ips)
        ua = agents[ip]
        day = rng.randrange(days)
        hour = rng.choices(range(24), weights=hours)[0]
        at = start + timedelta(days=day, hours=hour, minutes=rng.randrange(60), seconds=rng.randrange(60))
        # Keep the final simulated day complete: avoid a partial next day.
        if day == days - 1 and hour == 23 and at.minute > 40:
            at = at.replace(minute=40)
        product, accessory, extra, _ = rng.choices(CATALOG, weights=[x[3] for x in CATALOG])[0]
        paths = ['/']
        if rng.random() < .36: paths.append('/search')
        paths += [f'/category/{product}', f'/product/{product}']
        if rng.random() < .67: paths.append(f'/product/{accessory}')
        if rng.random() < .34: paths.append(f'/product/{extra}')
        if rng.random() < .43:
            paths.append('/cart')
            if rng.random() < .56:
                paths.append('/checkout')
                if rng.random() < .83: paths.append('/order/success')
        if rng.random() < .06: paths.append('/help/shipping')
        for path in paths:
            at += timedelta(seconds=rng.randint(5, 110))
            qpath = path + (f'?from=search&q={product}' if path.startswith('/product/') and rng.random() < .13 else '')
            status = rng.choices([200, 301, 404, 500, 503], weights=[944, 29, 18, 6, 3])[0]
            if status == 404 and rng.random() < .5: qpath = '/unavailable'
            size = rng.randint(600, 42000) if status == 200 else rng.randint(100, 3500)
            stamp = f'{at.day:02d}/{MONTHS[at.month-1]}/{at.year:04d}:{at.hour:02d}:{at.minute:02d}:{at.second:02d} {at.strftime("%z")}'
            line = f'{ip} - - [{stamp}] "GET {qpath} HTTP/1.1" {status} {size} "-" "{ua}"'
            events.append((at.timestamp(), rng.random(), line))
    events.sort(key=lambda t: (t[0], t[1]))
    output.parent.mkdir(parents=True, exist_ok=True)
    def write(f):
        for _, _, line in events: f.write(line + '\n')
        # A small, labeled invalid sample checks parser error handling.
        for i in range(17): f.write(f'INVALID DEMO LINE {i}\n')
    with output.open('wb') as raw:
        if output.suffix == '.gz':
            with gzip.GzipFile(filename='', mode='wb', fileobj=raw, mtime=0) as zipped:
                with io.TextIOWrapper(zipped, encoding='utf-8', newline='\n') as f: write(f)
        else:
            with io.TextIOWrapper(raw, encoding='utf-8', newline='\n') as f: write(f)
    return len(events)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, default=Path('data/access_demo.log.gz'))
    p.add_argument('--sessions', type=int, default=8000)
    p.add_argument('--seed', type=int, default=20261225)
    p.add_argument('--days', type=int, default=14)
    a = p.parse_args()
    count = generate(a.output, a.sessions, a.seed, a.days)
    print(f'Synthetic log created: {a.output}; valid events={count:,}; deliberately malformed=17; requested sessions={a.sessions:,}; seed={a.seed}')

if __name__ == '__main__': main()
