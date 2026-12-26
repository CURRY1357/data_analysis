#!/usr/bin/env python3
"""Local dashboard server with an endpoint for importing access logs."""
from __future__ import annotations
import argparse
import json
import sys
import tempfile
import threading
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent.parent
MAX_UPLOAD = 100 * 1024 * 1024


def make_handler(web_dir: Path, output_dir: Path):
    lock = threading.Lock()

    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(web_dir), **kwargs)

        def _json(self, status: int, data: dict):
            body = json.dumps(data, ensure_ascii=False).encode('utf-8')
            self.send_response(status)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if urlsplit(self.path).path == '/api/summary':
                current = output_dir / 'latest_summary.json'
                source = current if current.is_file() else web_dir / 'data' / 'summary.json'
                try:
                    self._json(200, json.loads(source.read_text(encoding='utf-8')))
                except (OSError, json.JSONDecodeError):
                    self._json(404, {'error': '请先运行演示数据分析'})
                return
            super().do_GET()

        def do_POST(self):
            if urlsplit(self.path).path != '/api/analyze':
                self._json(404, {'error': '接口不存在'}); return
            origin = self.headers.get('Origin')
            host = self.headers.get('Host', '')
            if origin and origin != f'http://{host}':
                self._json(403, {'error': '请从本地分析页面导入日志'}); return
            if self.headers.get_content_type() != 'application/octet-stream' or not self.headers.get('X-Log-Name'):
                self._json(400, {'error': '请选择日志文件后重试'}); return
            try:
                length = int(self.headers.get('Content-Length', '0'))
            except ValueError:
                self._json(400, {'error': '文件长度无效'}); return
            if length < 1 or length > MAX_UPLOAD:
                self.close_connection = True
                self._json(413, {'error': '请选择 100 MB 以内的日志文件'}); return
            if not lock.acquire(blocking=False):
                self.close_connection = True
                self._json(409, {'error': '正在处理其他日志，请稍后重试'}); return
            try:
                try:
                    from analyze import analyze
                except (ImportError, SystemExit):
                    self._json(503, {'error': '分析功能需要安装依赖：python3 -m pip install -r requirements.txt'}); return
                name = Path(unquote(self.headers['X-Log-Name']).replace('\\', '/')).name
                if name in ('', '.', '..') or len(name) > 120: name = 'access.log'
                with tempfile.TemporaryDirectory(prefix='access_lab_') as temp:
                    source = Path(temp) / name
                    remaining = length
                    with source.open('wb') as f:
                        while remaining:
                            block = self.rfile.read(min(remaining, 1024 * 1024))
                            if not block: raise ValueError('文件接收不完整，请重新选择文件')
                            f.write(block); remaining -= len(block)
                    summary, _ = analyze(source, output_dir, output_dir / 'latest_summary.json',
                                         10000, .025, .2, 1.1, '导入日志：' + name)
                self._json(200, summary)
            except (ValueError, OSError) as exc:
                self._json(400, {'error': str(exc)})
            except Exception as exc:
                print(f'日志分析异常: {exc}', file=sys.stderr)
                self._json(500, {'error': '分析过程中出现问题，请检查日志格式及终端输出'})
            finally:
                lock.release()

    return Handler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', type=int, default=8080)
    parser.add_argument('--open', action='store_true', help='启动后打开浏览器')
    args = parser.parse_args()
    try:
        with ThreadingHTTPServer((args.host, args.port), make_handler(ROOT/'web', ROOT/'outputs')) as server:
            actual_port = server.server_address[1]
            address = f'http://{args.host}:{actual_port}'
            print(f'网站日志分析系统：{address}  （按 Ctrl+C 退出）', flush=True)
            if args.open: threading.Timer(0.5, webbrowser.open, args=(address,)).start()
            server.serve_forever()
    except OSError as exc:
        print(f'服务启动失败：{exc}。可尝试 --port 8081。', file=sys.stderr)
        raise SystemExit(1)
    except KeyboardInterrupt:
        print('\n分析服务已关闭。')

if __name__ == '__main__': main()
