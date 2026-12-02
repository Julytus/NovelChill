#!/usr/bin/env python3
"""Server cục bộ cho thư viện truyện: phục vụ c:\\Truyen qua http://127.0.0.1:8765
và cung cấp API để thêm / sửa / xoá truyện ngay trên giao diện.

    python _tools/serve.py [--port 8765] [--no-browser] [--lan]

Mặc định chỉ nghe trên 127.0.0.1. Với --lan, điện thoại/máy khác cùng wifi vào đọc được (CHỈ ĐỌC:
chỉ thấy trang thư viện + thư mục truyen/ + API tìm kiếm). Mọi yêu cầu ghi (POST) chỉ nhận từ chính máy này
và phải có Origin trùng với server.
"""
import argparse
import glob
import hashlib
import html
import posixpath
import socket
import json
import os
import re
import shutil
import sys
import threading
import time
import traceback
import unicodedata
import uuid
import webbrowser
from datetime import datetime
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs, unquote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_book as bb  # noqa: E402

ROOT = bb.ROOT
GOC = os.path.join(ROOT, '_goc')
TRASH = os.path.join(GOC, '_da_xoa')
MAX_UPLOAD = 600 * 1024 * 1024
LOCK = threading.Lock()          # chỉ một thao tác ghi tại một thời điểm
PLANS = {}                       # token -> {'plan', 'file', 't'}


def safe_name(name):
    name = unicodedata.normalize('NFC', os.path.basename(name or 'upload.epub'))
    name = re.sub(r'[\\/:*?"<>|\x00-\x1f]', '_', name).strip(' .') or 'upload.epub'
    if not name.lower().endswith('.epub'):
        name += '.epub'
    return name


def lan_ips():
    """IP trong mạng nội bộ, ưu tiên dải wifi gia đình (192.168.x / 10.x / 172.16-31.x); card VPN/ảo xếp sau."""
    ips = set()
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ips.add(info[4][0])
    except OSError:
        pass
    try:  # IP của card đang ra mạng (UDP connect không gửi gói tin nào)
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sk:
            sk.connect(('10.255.255.255', 1))
            ips.add(sk.getsockname()[0])
    except OSError:
        pass

    def rank(ip):
        a, b_ = (int(x) for x in ip.split('.')[:2])
        if a == 192 and b_ == 168:
            return 0
        if a == 10:
            return 1
        if a == 172 and 16 <= b_ <= 31:
            return 3 if b_ >= 17 else 2   # 172.17+ thường là card ảo WSL/Docker/Hyper-V
        return 4
    return sorted((ip for ip in ips if not ip.startswith(('127.', '169.254.'))), key=lambda ip: (rank(ip), ip))


# ---------------------------------------------------------------- tìm trong nội dung
_FOLD = {}
for _cp in range(0xC0, 0x1EFF + 1):
    _b = unicodedata.normalize('NFD', chr(_cp))[0]
    if _b != chr(_cp) and len(_b) == 1 and _b.isascii():
        _FOLD[_cp] = _b.lower()
_FOLD[ord('đ')] = 'd'
_FOLD[ord('Đ')] = 'd'
P_RE = re.compile(r'<p class="block_2"[^>]*>(.*?)</p>', re.S)
H2_RE = re.compile(r'<h2[^>]*>(.*?)</h2>', re.S)
TAG_RE = re.compile(r'<[^>]+>')
SEARCH = {'key': None, 'chs': []}   # giữ văn bản của 1 truyện gần nhất trong bộ nhớ
SEARCH_LOCK = threading.Lock()


def fold(s):
    return s.lower().translate(_FOLD)   # giữ nguyên độ dài → vị trí khớp dùng chung với văn bản gốc


def book_text(b):
    mp = os.path.join(b, 'data', 'meta.json')
    key = (b, os.path.getmtime(mp))
    with SEARCH_LOCK:
        if SEARCH['key'] != key:
            chs = []
            for f in glob.glob(os.path.join(b, 'data', '*', 'Chapter_*.html')):
                n = int(re.search(r'(\d+)\.html$', f).group(1))
                src = open(f, encoding='utf-8').read()
                h = H2_RE.search(src)
                text = '\n'.join(html.unescape(TAG_RE.sub('', x)).strip() for x in P_RE.findall(src))
                chs.append({'n': n, 'title': html.unescape(TAG_RE.sub('', h.group(1))).strip() if h else 'Chương %d' % n,
                            'text': text, 'low': text.lower(), 'fold': None})
            chs.sort(key=lambda c: c['n'])
            SEARCH.update(key=key, chs=chs)
        return SEARCH['chs']


def search_book(b, q, limit=300, per=2, ctx=70):
    q = unicodedata.normalize('NFC', q or '').strip()
    if len(q) < 2:
        raise bb.BuildError('Gõ ít nhất 2 ký tự.')
    exact = fold(q) != q.lower()          # có dấu → khớp đúng dấu; không dấu → khớp mọi dấu
    needle = q.lower() if exact else fold(q)
    total, nch, out = 0, 0, []
    for c in book_text(b):
        if exact:
            hay = c['low']
        else:
            if c['fold'] is None:
                c['fold'] = c['low'].translate(_FOLD)
            hay = c['fold']
        k = hay.count(needle)
        if not k:
            continue
        total += k
        nch += 1
        if len(out) >= limit:
            continue
        snips, i, t = [], hay.find(needle), c['text']
        while i >= 0 and len(snips) < per:
            a, e = max(0, i - ctx), min(len(t), i + len(needle) + ctx)
            snips.append([a > 0, t[a:i].replace('\n', ' '), t[i:i + len(needle)], t[i + len(needle):e].replace('\n', ' '), e < len(t)])
            i = hay.find(needle, i + len(needle) + ctx)
        out.append({'ch': c['n'], 'title': c['title'], 'count': k, 'snippets': snips})
    return {'total': total, 'chapters': nch, 'results': out, 'truncated': nch > len(out), 'exact': exact}


def same_file(a, b):
    if os.path.getsize(a) != os.path.getsize(b):
        return False
    h = lambda p: hashlib.md5(open(p, 'rb').read()).hexdigest()
    return h(a) == h(b)


def find_book(dirname):
    """Trả về đường dẫn truyện nếu dirname đúng là một truyện trong thư viện (chặn path traversal)."""
    for b in bb.books():
        if os.path.basename(b) == unicodedata.normalize('NFC', dirname or ''):
            return b
    raise bb.BuildError('Không tìm thấy truyện "%s".' % dirname)


def drop_plan(token):
    e = PLANS.pop(token, None)
    if e:
        e['plan']['cleanup']()
    return e


def gc_plans():
    for t, e in list(PLANS.items()):
        if time.time() - e['t'] > 3600:
            drop_plan(t)


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=ROOT, **kw)

    def log_message(self, fmt, *args):
        line = fmt % args
        if '/api/ping' in line:
            return
        if '/api/' in line or not str(args[1] if len(args) > 1 else '').startswith(('2', '3')):
            sys.stderr.write('%s  %s\n' % (datetime.now().strftime('%H:%M:%S'), line))
            sys.stderr.flush()

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()

    # ---------------------------------------------------------------- helpers
    def send_json(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def read_json(self):
        n = int(self.headers.get('Content-Length') or 0)
        if n > 1024 * 1024:
            raise bb.BuildError('Yêu cầu quá lớn.')
        return json.loads(self.rfile.read(n) or b'{}')

    def is_local(self):
        return self.client_address[0] in ('127.0.0.1', '::1')

    def same_origin(self):
        host = self.headers.get('Host', '')
        origin = self.headers.get('Origin')
        ok_hosts = {'127.0.0.1:%d' % self.server.server_port, 'localhost:%d' % self.server.server_port}
        return host in ok_hosts and origin in ('http://' + h for h in ok_hosts)

    # ---------------------------------------------------------------- routes
    def do_GET(self):
        url = urlparse(self.path)
        path = posixpath.normpath(unquote(url.path))
        if not self.is_local() and not (path in ('/', '/index.html', '/favicon.ico') or path.startswith(('/truyen/', '/api/'))):
            return self.send_error(404)    # máy khác trong wifi: chỉ được xem thư viện + truyện
        if url.path == '/api/ping':
            r = {'ok': True, 'edit': self.is_local()}
            if self.is_local() and self.server.lan:
                r['lan'] = ['http://%s:%d/' % (ip, self.server.server_port) for ip in lan_ips()]
            return self.send_json(r)
        if url.path == '/api/search':
            q = parse_qs(url.query)
            try:
                b = find_book((q.get('dir') or [''])[0])
                return self.send_json(search_book(b, (q.get('q') or [''])[0]))
            except bb.BuildError as e:
                return self.send_json({'error': str(e)}, 400)
        if self.path == '/favicon.ico':  # trang chương/mục lục không có favicon riêng
            self.send_response(204)
            self.end_headers()
            return
        return super().do_GET()

    def do_POST(self):
        if not self.is_local() or not self.same_origin():
            return self.send_json({'error': 'Từ chối: yêu cầu không đến từ trang thư viện.'}, 403)
        url = urlparse(self.path)
        route = {'/api/upload': self.api_upload, '/api/import': self.api_import, '/api/cancel': self.api_cancel,
                 '/api/book': self.api_book, '/api/delete': self.api_delete}.get(url.path)
        if not route:
            return self.send_json({'error': 'Không có API này.'}, 404)
        try:
            route(url)
        except bb.BuildError as e:
            self.send_json({'error': str(e)}, 400)
        except Exception as e:  # lỗi bất ngờ: trả chi tiết để dễ báo lại
            traceback.print_exc()
            self.send_json({'error': 'Lỗi xử lý: %s' % e}, 500)

    def api_upload(self, url):
        n = int(self.headers.get('Content-Length') or 0)
        if not n:
            raise bb.BuildError('File rỗng.')
        if n > MAX_UPLOAD:
            raise bb.BuildError('File quá lớn (> 600MB).')
        name = safe_name(unquote(parse_qs(url.query).get('name', ['upload.epub'])[0]))
        os.makedirs(GOC, exist_ok=True)
        path = os.path.join(GOC, name)
        stem, ext = os.path.splitext(path)
        k = 2
        while os.path.exists(path):
            path = '%s (%d)%s' % (stem, k, ext)
            k += 1
        left = n
        with open(path, 'wb') as f:
            while left:
                chunk = self.rfile.read(min(left, 1 << 20))
                if not chunk:
                    break
                f.write(chunk)
                left -= len(chunk)
        # tải lại đúng file đã có trong _goc → dùng file cũ, không tạo bản "(2)"
        reused = False
        if path != os.path.join(GOC, name) and same_file(path, os.path.join(GOC, name)):
            os.remove(path)
            path, reused = os.path.join(GOC, name), True
        try:
            plan = bb.analyze(path)
        except Exception as e:
            if not reused:
                os.remove(path)
            raise bb.BuildError('Không đọc được EPUB: %s' % e)
        gc_plans()
        token = uuid.uuid4().hex
        PLANS[token] = {'plan': plan, 'file': path, 'reused': reused, 't': time.time()}
        r = bb.report(plan)
        existing = {os.path.basename(b): json.load(open(os.path.join(b, 'data', 'meta.json'), encoding='utf-8'))['id']
                    for b in bb.books()}
        r['existingDirs'] = existing
        r['file'] = os.path.basename(path)
        self.send_json({'token': token, 'report': r})

    def api_import(self, url):
        q = self.read_json()
        e = PLANS.get(q.get('token'))
        if not e:
            raise bb.BuildError('Phiên tải lên đã hết hạn — hãy tải file lại.')
        plan = e['plan']
        if q.get('title'):
            plan['title'] = unicodedata.normalize('NFC', q['title'].strip())
        if 'author' in q:
            plan['author'] = unicodedata.normalize('NFC', (q['author'] or '').strip())
        group = int(q.get('group') or 0)
        if plan['kind'] == 'phần' and group > 0:
            n = len(plan['chapters'])
            plan['vols'] = [[s, 'Phần %d' % (i + 1), ''] for i, s in enumerate(range(1, n + 1, group))]
        with LOCK:
            dest = bb.write_book(plan, (q.get('id') or '').strip(), q.get('dir'), bool(q.get('force')),
                                 log=lambda m: sys.stderr.write(m + '\n'))
        drop_plan(q['token'])
        self.send_json({'ok': True, 'dir': os.path.basename(dest)})

    def api_cancel(self, url):
        q = self.read_json()
        e = drop_plan(q.get('token'))
        if e and not e.get('reused') and os.path.exists(e['file']):
            os.remove(e['file'])
        self.send_json({'ok': True})

    def api_book(self, url):
        q = self.read_json()
        with LOCK:
            b = find_book(q.get('dir'))
            mp = os.path.join(b, 'data', 'meta.json')
            m = json.load(open(mp, encoding='utf-8'))
            for k in ('title', 'author', 'description'):
                if k in q and isinstance(q[k], str):
                    v = unicodedata.normalize('NFC', q[k].strip())
                    if k == 'title' and not v:
                        raise bb.BuildError('Tên truyện không được để trống.')
                    m[k] = v
            with open(mp, 'w', encoding='utf-8', newline='\n') as f:
                json.dump(m, f, ensure_ascii=False, indent=2)
            bb.render(b)
            bb.library()
        self.send_json({'ok': True})

    def api_delete(self, url):
        q = self.read_json()
        with LOCK:
            b = find_book(q.get('dir'))
            os.makedirs(TRASH, exist_ok=True)
            dest = os.path.join(TRASH, '%s %s' % (os.path.basename(b), datetime.now().strftime('%Y%m%d-%H%M%S')))
            shutil.move(b, dest)
            bb.library()
        self.send_json({'ok': True, 'movedTo': os.path.relpath(dest, ROOT)})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--port', type=int, default=8765)
    ap.add_argument('--no-browser', action='store_true')
    ap.add_argument('--lan', action='store_true', help='cho điện thoại cùng wifi vào đọc (chỉ đọc)')
    a = ap.parse_args()
    url = 'http://127.0.0.1:%d/' % a.port
    try:
        srv = ThreadingHTTPServer(('0.0.0.0' if a.lan else '127.0.0.1', a.port), Handler)
        srv.lan = a.lan
    except OSError:
        print('Cổng %d đang bận — có thể thư viện đã chạy sẵn. Mở %s' % (a.port, url))
        if not a.no_browser:
            webbrowser.open(url)
        return
    print('Thư viện đang chạy tại %s  (Ctrl+C để tắt)' % url, flush=True)
    if a.lan:
        ips = lan_ips()
        print('Đọc trên điện thoại (cùng wifi, chỉ đọc): ' + ('  '.join('http://%s:%d/' % (ip, a.port) for ip in ips) or '(không tìm thấy IP mạng)'), flush=True)
        print('Nếu Windows hỏi tường lửa: chọn cho phép trên mạng Riêng tư (Private).', flush=True)
    if not a.no_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        for t in list(PLANS):
            drop_plan(t)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')
    main()
