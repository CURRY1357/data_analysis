"""Check session boundaries, parser, deduplication, and rule metric denominators."""
import tempfile
import unittest
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from analyze import analyze, parse_line

UA='Mozilla/5.0 (Windows NT 10.0) Chrome/126.0 Safari/537.36 Edg/126.0'
def line(ip,stamp,path,status=200):
    return f'{ip} - - [01/Dec/2026:{stamp} +0800] "GET {path} HTTP/1.1" {status} 123 "-" "{UA}"\n'

class PipelineTest(unittest.TestCase):
    def test_parse(self):
        row=parse_line(line('192.0.2.1','10:00:00','/product/phone?campaign=x'))
        self.assertEqual(row['path'],'/product/phone')
        self.assertEqual(row['browser'],'Edge')
        self.assertEqual(row['os'],'Windows')
        self.assertIsNone(parse_line('not a log'))

    def test_end_to_end(self):
        rows=[line('192.0.2.1','10:00:00','/product/phone'),
              line('192.0.2.1','10:01:00','/product/phone'),
              line('192.0.2.1','10:06:00','/product/mouse'),
              line('192.0.2.1','10:45:00','/product/charger'),
              line('192.0.2.2','10:00:00','/product/phone'),
              line('192.0.2.2','10:02:00','/product/mouse'),
              line('192.0.2.2','10:03:00','/product/charger',404),'bad line\n']
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); log=root/'access.log'; log.write_text(''.join(rows),encoding='utf-8')
            summary,_=analyze(log,root/'runs',root/'web'/'summary.json',3,0.1,0.1,1.0,'test')
            self.assertEqual(summary['metrics']['pv'],7)
            self.assertEqual(summary['metrics']['uv_ip'],2)
            self.assertEqual(summary['metrics']['sessions'],3)
            self.assertEqual(summary['meta']['invalid_lines'],1)
            self.assertEqual(summary['metrics']['errors_4xx_5xx'],1)
            self.assertEqual(len(summary['recent_requests']),7)
            self.assertEqual(summary['recent_requests'][0]['path'],'/product/charger')
            self.assertEqual(summary['recent_requests'][0]['browser'],'Edge')
            self.assertIn('+0800',summary['recent_requests'][0]['time'])
            rules=summary['association']['rules']
            rule=next(r for r in rules if r['source']=='/product/phone' and r['target']=='/product/mouse')
            self.assertEqual(rule['joint_sessions'],2)
            self.assertEqual(rule['source_sessions'],2)
            self.assertAlmostEqual(rule['support'],2/3,places=5)
            self.assertEqual(rule['confidence'],1.0)
            self.assertAlmostEqual(rule['lift'],1.5,places=5)
            self.assertFalse(any('charger' in r['target'] for r in rules))

if __name__=='__main__': unittest.main()

class HoldoutTest(unittest.TestCase):
    def test_no_future_leakage(self):
        import sqlite3
        from sequence import evaluate
        db = sqlite3.connect(':memory:')
        db.execute('create table events(ip,ts,path,status)')
        for ip, start, pages in [('a',0,'AB'),('b',79,'ABC'),('c',97,'AACD')]:
            db.executemany('insert into events values(?,?,?,200)',
                           [(ip,start+i,'/product/'+x) for i,x in enumerate(pages)])
        e = evaluate(db)
        self.assertEqual((e['train'],e['excluded'],e['test'],e['samples']), (1,1,1,2))
        self.assertTrue(all(r['hit3']==0 for r in e['rows']))
        db.close()
