#!/usr/bin/env python3
"""Parse an access log into Arrow/Parquet, aggregate metrics and mine association rules."""
from __future__ import annotations
import argparse
import gzip
import ipaddress
import itertools
import json
import os
import re
import sqlite3
import sys
import tempfile
import time
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

try:
    import pyarrow as pa
    import pyarrow.compute as pc
    import pyarrow.dataset as ds
    import pyarrow.parquet as pq
except ImportError:
    raise SystemExit('缺少 pyarrow。请先执行：python -m pip install -r requirements.txt')

BASE = Path(__file__).resolve().parent.parent
PATTERN = re.compile(r'^(?P<ip>\S+) \S+ \S+ \[(?P<timestamp>[^\]]+)\] "(?P<method>[A-Z]+) (?P<url>\S+) HTTP/\d(?:\.\d)?" (?P<status>\d{3}) (?P<bytes>\d+|-)(?:\s+"[^"]*"\s+"(?P<ua>[^"]*)")?')
STAMP = re.compile(r'^(\d{2})/([A-Za-z]{3})/(\d{4}):(\d{2}):(\d{2}):(\d{2}) ([+-])(\d{2})(\d{2})$')
MONTHS = {name: i for i, name in enumerate(('Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'), 1)}
SCHEMA = pa.schema([
    ('ip',pa.string()),('ts',pa.int64()),('date',pa.string()),('hour',pa.int8()),('visited_at',pa.string()),
    ('method',pa.string()),('path',pa.string()),('status',pa.int16()),('size',pa.int64()),
    ('browser',pa.string()),('os',pa.string()),
])


def browser(ua: str) -> str:
    if any(x in ua for x in ('Edg/', 'EdgA/', 'EdgiOS/')): return 'Edge'
    if 'Firefox/' in ua or 'FxiOS/' in ua: return 'Firefox'
    if 'Chrome/' in ua or 'CriOS/' in ua: return 'Chrome'
    if 'Safari/' in ua: return 'Safari'
    return 'Other'


def os_name(ua: str) -> str:
    if 'Android' in ua: return 'Android'
    if 'iPhone' in ua or 'iPad' in ua: return 'iOS'
    if 'Windows' in ua: return 'Windows'
    if 'Macintosh' in ua or 'Mac OS X' in ua: return 'macOS'
    if 'Linux' in ua: return 'Linux'
    return 'Other'


def parse_line(line: str):
    m = PATTERN.match(line.rstrip('\n'))
    if not m: return None
    d = m.groupdict()
    try:
        match = STAMP.fullmatch(d['timestamp'])
        if not match: return None
        day, month, year, hour, minute, second, sign, zh, zm = match.groups()
        if month not in MONTHS or int(zh) > 23 or int(zm) > 59: return None
        offset = timedelta(hours=int(zh), minutes=int(zm)) * (1 if sign == '+' else -1)
        t = datetime(int(year), MONTHS[month], int(day), int(hour), int(minute), int(second), tzinfo=timezone(offset))
        ip = str(ipaddress.ip_address(d['ip']))
        status = int(d['status'])
        if not 100 <= status <= 599: return None
        path = urlsplit(d['url']).path or '/'
        return {'ip':ip, 'ts':int(t.timestamp()), 'date':t.strftime('%Y-%m-%d'), 'hour':t.hour,
                'visited_at':t.strftime('%Y-%m-%d %H:%M:%S %z'),
                'method':d['method'], 'path':path, 'status':status,
                'size':int(d['bytes']) if d['bytes'] != '-' else 0,
                'browser':browser(d['ua'] or ''), 'os':os_name(d['ua'] or '')}
    except (ValueError, OverflowError):
        return None


def ingest(log: Path, parquet_dir: Path, batch_size: int) -> tuple[int,int]:
    """Batch into dated Parquet files. The selected input is read-only."""
    valid = invalid = batch_num = 0
    rows = []
    def flush():
        nonlocal batch_num
        if not rows: return
        table = pa.Table.from_pylist(rows, schema=SCHEMA)
        pq.write_to_dataset(table, root_path=str(parquet_dir), partition_cols=['date'],
                            compression='zstd', basename_template=f'part-{batch_num:06d}-{{i}}.parquet')
        rows.clear(); batch_num += 1
    with log.open('rb') as probe:
        compressed = probe.read(2) == b'\x1f\x8b'
    opener = gzip.open if compressed else open
    with opener(log, 'rt', encoding='utf-8', errors='replace') as f:
        for line in f:
            row = parse_line(line)
            if row is None: invalid += 1; continue
            valid += 1; rows.append(row)
            if len(rows) >= batch_size: flush()
    flush()
    if valid == 0: raise ValueError('没有可解析的访问记录。请检查 Nginx/Apache combined 日志格式。')
    return valid, invalid


def accumulate_counts(batch: pa.RecordBatch, field: str, target: Counter) -> None:
    for row in pc.value_counts(batch.column(batch.schema.get_field_index(field))).to_pylist():
        target[row['values']] += row['counts']


def mine_sessions(db_path: Path, min_support: float, min_confidence: float, min_lift: float):
    """IP + 30-minute idle time defines a session. Apriori produces 1→1 rules.

    SQLite sorts event keys on disk to avoid keeping the full log in RAM. Support
    denominator is all reconstructed sessions, including sessions with no product.
    """
    singles, pairs = Counter(), Counter()
    session_count = 0
    with sqlite3.connect(db_path) as conn:
        conn.execute('CREATE INDEX idx_events_ip_ts ON events(ip, ts)')
        conn.execute('CREATE TABLE transactions (items TEXT NOT NULL)')
        def finish(items):
            nonlocal session_count
            session_count += 1
            singles.update(items)
            conn.execute('INSERT INTO transactions VALUES (?)', (json.dumps(sorted(items)),))
        current_ip = None; last_ts = None; items = set()
        cursor = conn.execute('SELECT ip,ts,path,status FROM events ORDER BY ip,ts,rowid')
        for ip, ts, path, status in cursor:
            if current_ip is None or ip != current_ip or ts - last_ts > 30*60:
                if current_ip is not None: finish(items)
                current_ip = ip; items = set()
            if path.startswith('/product/') and 200 <= status < 400: items.add(path)
            last_ts = ts
        if current_ip is not None: finish(items)
        conn.commit()
        # Apriori property: a frequent pair cannot contain an infrequent item.
        frequent_items = {x for x, n in singles.items() if n / session_count >= min_support} if session_count else set()
        for (encoded,) in conn.execute('SELECT items FROM transactions'):
            filtered = [x for x in json.loads(encoded) if x in frequent_items]
            pairs.update(itertools.combinations(filtered, 2))
    result = []
    if session_count == 0: return session_count, result
    for (a,b), count in pairs.items():
        support = count/session_count
        if support < min_support: continue
        for src, dst in [(a,b),(b,a)]:
            confidence = count/singles[src]
            lift = confidence/(singles[dst]/session_count)
            if confidence >= min_confidence and lift >= min_lift:
                result.append({'source':src,'target':dst,'support':round(support,6),
                               'confidence':round(confidence,6),'lift':round(lift,6),
                               'joint_sessions':count,'source_sessions':singles[src],
                               'target_sessions':singles[dst]})
    result.sort(key=lambda r:(-r['lift'],-r['confidence'],-r['support'],r['source'],r['target']))
    return session_count, result


def analyze(log: Path, out: Path, report: Path, batch_size: int, min_support: float,
            min_confidence: float, min_lift: float, source_label: str):
    start = time.perf_counter()
    if not log.is_file(): raise FileNotFoundError(f'找不到日志文件：{log}')
    run_id = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    run_dir = out / run_id
    parquet_dir = run_dir / 'parquet'
    parquet_dir.mkdir(parents=True, exist_ok=False)
    valid, invalid = ingest(log, parquet_dir, batch_size)
    dataset = ds.dataset(parquet_dir, format='parquet', partitioning='hive')
    counters = {k:Counter() for k in ['date','hour','path','status','browser','os','ip']}
    ips = set(); total_bytes = 0
    db_path = run_dir / 'sessions.sqlite3'
    conn = sqlite3.connect(db_path)
    conn.execute('CREATE TABLE events (ip TEXT NOT NULL, ts INTEGER NOT NULL, path TEXT NOT NULL, status INTEGER NOT NULL, visited_at TEXT NOT NULL, browser TEXT NOT NULL, os TEXT NOT NULL, method TEXT NOT NULL)')
    scanner = dataset.scanner(columns=['ip','ts','date','hour','visited_at','path','status','size','browser','os','method'],batch_size=batch_size)
    for batch in scanner.to_batches():
        for key in counters: accumulate_counts(batch,key,counters[key])
        d = batch.to_pydict(); ips.update(d['ip']); total_bytes += sum(d['size'])
        conn.executemany('INSERT INTO events VALUES (?,?,?,?,?,?,?,?)',zip(d['ip'],d['ts'],d['path'],d['status'],d['visited_at'],d['browser'],d['os'],d['method']))
    conn.commit()
    recent_requests = [dict(zip(('ip','time','method','path','status','browser','os'),row))
                       for row in conn.execute('SELECT ip,visited_at,method,path,status,browser,os FROM events ORDER BY ts DESC,rowid DESC LIMIT 200')]
    from sequence import evaluate
    evaluation = evaluate(conn)
    conn.close()
    session_count, rules = mine_sessions(db_path, min_support, min_confidence, min_lift)
    errors = sum(n for code,n in counters['status'].items() if code>=400)
    ok = sum(n for code,n in counters['status'].items() if 200<=code<400)
    def ranked(key, n=None): return [{'name':str(a),'count':b} for a,b in counters[key].most_common(n)]
    dates = sorted(counters['date'])
    summary = {
        "evaluation":evaluation,
        'meta':{'engine':'Apache Arrow / Parquet + SQLite + Apriori', 'arrow_version':pa.__version__,
                'input_file':log.name,'source_label':source_label,'run_id':run_id,
                'valid_lines':valid,'invalid_lines':invalid,'total_lines':valid+invalid,
                'date_start':dates[0],'date_end':dates[-1], 'timezone_note':'按访问日志中的时区读取日期和小时',
                'elapsed_seconds':round(time.perf_counter()-start,3), 'batch_size':batch_size},
        'metrics':{'pv':valid,'uv_ip':len(ips),'sessions':session_count, 'successful_2xx_3xx':ok,
                   'errors_4xx_5xx':errors,'error_rate':round(errors/valid,6),'bytes':total_bytes},
        'daily':[{'date':date,'count':counters['date'][date]} for date in dates],
        'hourly':[{'hour':h,'count':counters['hour'].get(h,0)} for h in range(24)],
        'top_pages':ranked('path',12),'top_ips':ranked('ip',8),'status_codes':ranked('status'),
        'browsers':ranked('browser'),'systems':ranked('os'),'recent_requests':recent_requests,
        'association':{'definition':'IP相同且相邻请求间隔不超过30分钟为同一会话；仅统计2xx/3xx的/product/页面；每会话每页面只计一次。',
                       'session_count':session_count,'min_support':min_support,
                       'min_confidence':min_confidence,'min_lift':min_lift,'rules':rules}
    }
    report.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(summary, ensure_ascii=False, indent=2)
    (run_dir/'summary.json').write_text(text+'\n',encoding='utf-8')
    # Readers see either the previous complete summary or the new complete one.
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=report.parent,
                                     prefix='.summary-', suffix='.tmp', delete=False) as f:
        temporary = Path(f.name)
        try:
            f.write(text+'\n'); f.flush(); os.fsync(f.fileno())
        except BaseException:
            temporary.unlink(missing_ok=True)
            raise
    os.replace(temporary, report)
    return summary, run_dir


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',type=Path,default=BASE/'data/access_demo.log.gz')
    p.add_argument('--output-dir',type=Path,default=BASE/'outputs')
    p.add_argument('--summary',type=Path,default=None)
    p.add_argument('--batch-size',type=int,default=10000)
    p.add_argument('--min-support',type=float,default=.025)
    p.add_argument('--min-confidence',type=float,default=.2)
    p.add_argument('--min-lift',type=float,default=1.1)
    p.add_argument('--source-label',default=None)
    a=p.parse_args()
    if a.batch_size<1 or not 0<a.min_support<=1 or not 0<=a.min_confidence<=1 or a.min_lift<0:
        p.error('批大小须为正整数，支持度为(0,1]，置信度为[0,1]，提升度不能为负')
    demo_paths = {(BASE/'data/access_demo.log').resolve(), (BASE/'data/access_demo.log.gz').resolve()}
    source_label = a.source_label or ('课程演示模拟数据' if a.input.resolve() in demo_paths else '用户提供的日志')
    summary_path = a.summary or (a.output_dir/'latest_summary.json')
    try: summary, directory = analyze(a.input,a.output_dir,summary_path,a.batch_size,a.min_support,a.min_confidence,a.min_lift,source_label)
    except Exception as exc: print(f'分析失败：{exc}',file=sys.stderr); raise
    print(json.dumps({'output_directory':str(directory),'summary':str(summary_path),**summary['meta'],**summary['metrics'],
                      'association_rules':len(summary['association']['rules'])},ensure_ascii=False,indent=2))

if __name__=='__main__': main()
