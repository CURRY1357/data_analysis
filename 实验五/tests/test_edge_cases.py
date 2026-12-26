"""Regression coverage for portable parsing and local log imports."""
import gzip
import json
import sys
import tempfile
import threading
import unittest
from datetime import datetime, timezone
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from analyze import analyze, parse_line
from serve import make_handler


def line(ip, timestamp, path, status=200, ua='Mozilla/5.0 Chrome/126 Safari/537.36'):
    return f'{ip} - - [{timestamp}] "GET {path} HTTP/1.1" {status} 42 "-" "{ua}"\n'


class PortableParsingTests(unittest.TestCase):
    def test_time_zone_ipv6_and_common_format(self):
        raw='2001:db8::1 - - [01/Dec/2026:10:00:00 +0800] "GET /product/phone?q=1 HTTP/2.0" 200 -'
        parsed=parse_line(raw)
        self.assertEqual(parsed['ip'],'2001:db8::1')
        self.assertEqual(parsed['path'],'/product/phone')
        self.assertEqual(parsed['ts'],int(datetime(2026,12,1,2,tzinfo=timezone.utc).timestamp()))
        self.assertEqual(parsed['size'],0)
        self.assertEqual(parsed['browser'],'Other')
        self.assertIsNone(parse_line(raw.replace('2001:db8::1','not-an-ip')))
        self.assertIsNone(parse_line(raw.replace('/Dec/','/Foo/')))

    def test_exact_thirty_minutes_and_gzip(self):
        # Deliberately unsorted. Exactly 30 min stays together; the next 30 min + 1 sec starts a session.
        rows=[line('192.0.2.1','01/Dec/2026:11:00:01 +0800','/product/charger'),
              line('192.0.2.1','01/Dec/2026:10:30:00 +0800','/product/mouse'),
              line('192.0.2.1','01/Dec/2026:10:00:00 +0800','/product/phone')]
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp); source=root/'input.gz'
            with gzip.open(source,'wt',encoding='utf-8') as f:f.writelines(rows)
            summary,_=analyze(source,root/'output',root/'web'/'data.json',2,.1,.1,0,'测试')
            self.assertEqual(summary['metrics']['pv'],3)
            self.assertEqual(summary['metrics']['sessions'],2)
            phone_mouse=next(x for x in summary['association']['rules'] if x['source']=='/product/phone' and x['target']=='/product/mouse')
            self.assertEqual(phone_mouse['joint_sessions'],1)
            self.assertEqual(phone_mouse['confidence'],1.0)

    def test_invalid_input_preserves_previous_summary(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);source=root/'bad.log';source.write_text('invalid\n')
            previous=root/'data'/'summary.json';previous.parent.mkdir();previous.write_text('{"old":true}')
            with self.assertRaises(ValueError): analyze(source,root/'output',previous,10,.1,.1,1.0,'测试')
            self.assertEqual(json.loads(previous.read_text()),{'old':True})


class LocalServerTests(unittest.TestCase):
    def test_import_endpoint(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);web=root/'web';(web/'data').mkdir(parents=True)
            (web/'index.html').write_text('<h1>dashboard</h1>',encoding='utf-8')
            server=ThreadingHTTPServer(('127.0.0.1',0),make_handler(web,root/'outputs'))
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                base=f'http://127.0.0.1:{server.server_port}'
                self.assertIn(b'dashboard',urlopen(base,timeout=5).read())
                content=(line('192.0.2.1','01/Dec/2026:10:00:00 +0800','/product/phone')+
                         line('192.0.2.1','01/Dec/2026:10:01:00 +0800','/product/mouse')).encode()
                request=Request(base+'/api/analyze',data=gzip.compress(content),method='POST',headers={
                    'Content-Type':'application/octet-stream','X-Log-Name':'imported.gz','Origin':base})
                with urlopen(request,timeout=10) as response: result=json.load(response)
                self.assertEqual(result['metrics']['pv'],2)
                self.assertEqual(result['meta']['source_label'],'导入日志：imported.gz')
                saved=json.loads((root/'outputs'/'latest_summary.json').read_text())
                self.assertEqual(saved['metrics']['sessions'],1)
                with urlopen(base+'/api/summary',timeout=5) as response:
                    self.assertEqual(json.load(response)['meta']['source_label'],'导入日志：imported.gz')
                self.assertFalse((web/'data'/'summary.json').exists())
                bad=Request(base+'/api/analyze',data=b'x',method='POST',headers={
                    'Content-Type':'application/octet-stream','X-Log-Name':'x.log','Origin':'https://elsewhere.invalid'})
                with self.assertRaises(HTTPError) as error:urlopen(bad,timeout=5)
                self.assertEqual(error.exception.code,403)
            finally:
                server.shutdown();server.server_close();thread.join(timeout=5)

if __name__=='__main__':unittest.main()
