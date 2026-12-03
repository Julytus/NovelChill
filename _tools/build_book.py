#!/usr/bin/env python3
"""Công cụ quản lý thư viện truyện tĩnh (c:\\Truyen).

Lệnh:
  python _tools/build_book.py convert <nguồn> --id <mã> [--dir "Tên thư mục"] [--title ...] [--author ...]
                                       [--group 100] [--force] [--dry-run]
      Chuyển một EPUB (file .epub hoặc thư mục EPUB đã giải nén) sang format đọc web:
        <Tên thư mục>/index.html            mục lục truyện
        <Tên thư mục>/data/<q>/Chapter_NNNN.html
        <Tên thư mục>/data/{reader.js, reader.css, toc.js, meta.json, cover.jpg}
      rồi tự chạy `render` cho truyện đó và `library`.

  python _tools/build_book.py render [thư mục truyện ...]
      Sinh lại index.html, data/reader.js, data/reader.css từ _tools/templates + meta.json + toc.js.
      Không đối số = mọi truyện. Dùng sau khi sửa template.

  python _tools/build_book.py library
      Quét truyen/*/data/meta.json, ghi lại truyen/library.js cho trang thư viện (index.html gốc).
"""
import argparse
import base64
import bisect
import glob
import gzip
import hashlib
import html
import json
import os
import re
import shutil
import sys
import tempfile
import unicodedata
import zipfile
from urllib.parse import unquote
from datetime import date
from html.parser import HTMLParser
from xml.etree import ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TPL = os.path.join(ROOT, '_tools', 'templates')
BOOKS = os.path.join(ROOT, 'truyen')   # mỗi truyện 1 thư mục con + library.js

CH_RE = re.compile(r'^\s*(chương|chapter|chuong|hồi|tiết|c\.)\s*[\dIVXLC]+', re.I)
VOL_RE = re.compile(r'^\s*(quyển|tập|volume|vol\.|q\.|q)\s*[\dIVXLC]+\b', re.I)
# đoạn ngắn chứa các mẫu này = watermark / quảng cáo của nhà làm ebook → bỏ
JUNK_RE = re.compile(r'dtv-?ebook|đọc (thêm )?truyện (hay )?tại|nguồn\s*:\s*(truyenfull|tangthuvien|metruyen|wikidich)'
                     r'|bach[.-]?ngoc[.-]?sach|truyenfull|^\s*\(?\s*https?://\S+\s*\)?\s*$', re.I)
# watermark chèn GIỮA đoạn văn (vd Cầu Ma: "… mỏi mệt. Đọc Truyện Online Tại Truyện FULL") → cắt bỏ cụm đó.
# Chỉ khớp các câu dẫn đã biết để không xoá nhầm lời văn; gặp mẫu mới thì thêm vào WM_LEADS / WM_SITES.
WM_LEADS = (r'Nguồn(?:\s+truyện)?(?:\s+tại)?', r'Đọc\s+Truyện\s+Online(?:\s+mới\s+nhất)?(?:\s+(?:tại|ở))?',
            r'Đọc\s+Truyện\s+Kiếm\s+Hiệp\s+Hay\s+Nhất', r'Text\s+được\s+lấy\s+tại',
            r'Bạn\s+đang\s+(?:đọc|xem)(?:\s+(?:truyện|chuyện))?(?:\s+được\s+(?:copy|sao\s+chép))?\s+tại',
            r'Truyện\s+được\s+(?:copy|lấy)\s+tại', r'xem\s+tại')
WM_SITES = r'truyenyy(?:\.c\.o\.m|\.com)?|chấm\s+c\.o\.m|T\.r\.u\.y\.e\.n\.f\.u\.l\.l\.vn|truy[eệ]n\s*full(?:\s*-\s*(?:https?://)?(?:www\.)?truyenfull)?(?:\.vn)?'
WM_RE = re.compile(r'\s*(?:(?:%s)\s*:?\s*(?:-\s*)?)?(?:https?://)?(?:www\.)?(?:%s)' % ('|'.join(WM_LEADS), WM_SITES), re.I)
# lời nhắn chống sao chép / quảng cáo của nhóm dịch (dài cỡ nào cũng bỏ)
AD_RE = re.compile(r'(duy nhất|chỉ đăng|nhóm dịch|dịch miễn phí|vui lòng|ủng hộ).{0,160}bach[.-]?ngoc[.-]?sach'
                   r'|bach[.-]?ngoc[.-]?sach.{0,160}(duy nhất|vui lòng|nhóm dịch|ủng hộ)', re.I)
TOC_PAGE_RE = re.compile(r'^\s*(mục lục|table of contents|contents)\s*$', re.I)
INLINE_KEEP = {'b', 'strong', 'i', 'em', 'u', 'sup', 'sub', 'br', 'small'}


def nfc(s):
    return unicodedata.normalize('NFC', s)


def norm_key(s):
    s = unicodedata.normalize('NFD', s.lower())
    s = ''.join(c for c in s if unicodedata.category(c) != 'Mn').replace('đ', 'd')
    return re.sub(r'\W+', '', s)


def clean_ws(s):
    return re.sub(r'\s+', ' ', s.replace('\xa0', ' ')).strip()


# ---------------------------------------------------------------- HTML parse
class BlockParser(HTMLParser):
    """Tách tài liệu XHTML thành các khối: ('h', level, text) và ('p', inner_html, text)."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.blocks = []
        self.cur = None  # [kind, level, html_parts, text_parts]
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style', 'head', 'title'):
            self.skip += 1
            return
        if re.fullmatch(r'h[1-6]', tag):
            self._flush()
            self.cur = ['h', int(tag[1]), [], []]
        elif tag in ('p', 'blockquote', 'li'):
            if not self.cur or self.cur[0] != 'h':
                self._flush()
                self.cur = ['p', 0, [], []]
        elif tag == 'div':
            self._flush()
        elif tag in INLINE_KEEP and self.cur:
            self.cur[2].append('<br>' if tag == 'br' else '<%s>' % tag)
            if tag == 'br':
                self.cur[3].append(' ')

    def handle_startendtag(self, tag, attrs):
        if tag == 'br' and self.cur:
            self.cur[2].append('<br>')
            self.cur[3].append(' ')

    def handle_endtag(self, tag):
        if tag in ('script', 'style', 'head', 'title'):
            self.skip = max(0, self.skip - 1)
            return
        if re.fullmatch(r'h[1-6]', tag) or tag in ('p', 'blockquote', 'li', 'div'):
            if self.cur and (tag[0] == 'h') == (self.cur[0] == 'h'):
                self._flush()
        elif tag in INLINE_KEEP and tag != 'br' and self.cur:
            self.cur[2].append('</%s>' % tag)

    def handle_data(self, data):
        if self.skip:
            return
        if self.cur is None:
            if not data.strip():
                return
            self.cur = ['p', 0, [], []]
        self.cur[2].append(html.escape(data, quote=False))
        self.cur[3].append(data)

    def _flush(self):
        c, self.cur = self.cur, None
        if not c:
            return
        text = clean_ws(''.join(c[3]))
        if not text:
            return
        if c[0] == 'h':
            self.blocks.append(('h', c[1], text))
        else:
            whole = re.sub(r'\s+', ' ', ''.join(c[2]).replace('\xa0', ' ')).strip()
            # nhiều EPUB dồn cả chương vào 1 <p>, ngăn đoạn bằng <br><br> → tách ra
            for inner in re.split(r'(?:\s*<br>\s*){2,}', whole):
                inner = re.sub(r'^(<br>\s*)+|(\s*<br>)+$', '', inner.strip())
                inner = re.sub(r'<(\w+)>\s*</\1>', '', WM_RE.sub('', inner)).strip()
                t = clean_ws(html.unescape(re.sub(r'<[^>]+>', ' ', inner)))
                if not t or (len(t) < 150 and JUNK_RE.search(t)) or AD_RE.search(t):
                    continue
                self.blocks.append(('p', inner, t))

    def close(self):
        super().close()
        self._flush()


def parse_blocks(raw):
    p = BlockParser()
    p.feed(raw)
    p.close()
    return p.blocks


# ---------------------------------------------------------------- EPUB read
NS = {'opf': 'http://www.idpf.org/2007/opf', 'dc': 'http://purl.org/dc/elements/1.1/',
      'c': 'urn:oasis:names:tc:opendocument:xmlns:container'}


def read_epub(src):
    """Trả về (root_dir, metadata dict, list spine paths, cover path|None, temp_dir|None)."""
    tmp = None
    if os.path.isfile(src):
        tmp = tempfile.mkdtemp(prefix='epub_')
        with zipfile.ZipFile(src) as z:
            for info in z.infolist():
                dest = os.path.realpath(os.path.join(tmp, info.filename))
                if not dest.startswith(os.path.realpath(tmp)):
                    continue  # chặn path traversal
                z.extract(info, tmp)
        src = tmp
    cont = ET.parse(os.path.join(src, 'META-INF', 'container.xml'))
    opf_rel = cont.find('.//c:rootfile', NS).get('full-path')
    opf_path = os.path.join(src, opf_rel)
    base = os.path.dirname(opf_path)
    opf = ET.parse(opf_path).getroot()

    def dc(name):
        e = opf.find('.//dc:' + name, NS)
        return clean_ws(e.text) if e is not None and e.text else ''

    meta = {'title': dc('title'), 'author': dc('creator'),
            'description': clean_ws(re.sub(r'<[^>]+>', ' ', html.unescape(dc('description'))))}
    manifest = {}
    cover = None
    for it in opf.iter('{%s}item' % NS['opf']):
        href = os.path.normpath(os.path.join(base, *it.get('href').split('/')))
        manifest[it.get('id')] = href
        if 'cover-image' in (it.get('properties') or ''):
            cover = href
    for m in opf.iter('{%s}meta' % NS['opf']):
        if m.get('name') == 'cover' and m.get('content') in manifest:
            cover = cover or manifest[m.get('content')]
    if cover and not re.search(r'\.(jpe?g|png|webp|gif)$', cover, re.I):
        cover = None
    spine = [manifest[r.get('idref')] for r in opf.iter('{%s}itemref' % NS['opf']) if r.get('idref') in manifest]
    spine = [p for p in spine if re.search(r'\.x?html?$', p, re.I)]
    # tên chương theo mục lục (toc.ncx / nav.xhtml) — dùng khi file chương bị thiếu
    toc_titles = {}
    for href in manifest.values():
        if not os.path.exists(href) or not re.search(r'\.ncx$|nav\.x?html$', href, re.I):
            continue
        raw = open(href, encoding='utf-8', errors='replace').read()
        pairs = re.findall(r'<text>([^<]*)</text>\s*</navLabel>\s*<content src="([^"#]+)', raw)
        pairs += [(t, h) for h, t in re.findall(r'<a[^>]*href="([^"#]+)[^"]*"[^>]*>([^<]*)</a>', raw)]
        for t, h in pairs:
            path = os.path.normpath(os.path.join(os.path.dirname(href), *unquote(h).split('/')))
            toc_titles.setdefault(path, clean_ws(html.unescape(t)))
    meta['toc_titles'] = toc_titles
    return src, meta, spine, cover, tmp


MISSING_NOTE = '<i>(Chương này bị thiếu trong file EPUB gốc.)</i>'


def extract(spine, book_title, toc_titles=None):
    """Phân loại tài liệu trong spine → chương / quyển / giới thiệu."""
    chapters, vols, skipped = [], [], []
    toc_titles = toc_titles or {}
    intro = ''
    title_key = norm_key(book_title)
    pending_vol = None
    for path in spine:
        if not os.path.exists(path):
            t = toc_titles.get(path)
            skipped.append((os.path.basename(path), 'THIẾU FILE trong EPUB', t or '?'))
            if t and CH_RE.match(t):  # giữ chỗ để thứ tự / điều hướng không bị lệch
                chapters.append({'title': t, 'paras': [MISSING_NOTE], 'src': os.path.basename(path), 'missing': True})
            continue
        with open(path, encoding='utf-8', errors='replace') as f:
            blocks = parse_blocks(f.read())
        heads = [b for b in blocks if b[0] == 'h']
        paras = [b for b in blocks if b[0] == 'p']
        text_len = sum(len(b[2]) for b in paras)
        name = os.path.basename(path)
        h_text = heads[0][2] if heads else ''
        vol_head = next((h[2] for h in heads if VOL_RE.match(h[2])), None)
        ch_head = next((h[2] for h in heads if CH_RE.match(h[2])), None)

        if TOC_PAGE_RE.match(h_text) or (not ch_head and len(paras) >= 5 and
                                         sum(1 for b in paras if CH_RE.match(b[2])) * 2 > len(paras)):
            skipped.append((name, 'trang mục lục', h_text))
            continue
        # trang quyển riêng (chỉ có tiêu đề quyển + có thể vài câu giới thiệu)
        if vol_head and not ch_head and text_len < 1500:
            pending_vol = [vol_head, ' '.join(b[2] for b in paras)[:300]]
            continue
        if vol_head and ch_head:
            pending_vol = [vol_head, '']
        is_intro = (not ch_head) and (
            norm_key(h_text) == title_key or re.search(r'intro|gioi.?thieu|van.?an', name, re.I)
            or (not chapters and text_len > 200 and not h_text))
        if is_intro:
            if not intro:
                intro = ' '.join(b[2] for b in paras)
            skipped.append((name, 'giới thiệu', h_text))
            continue
        if not (ch_head or (h_text and text_len > 200)):
            skipped.append((name, 'không phải chương', h_text or (paras[0][2][:60] if paras else '')))
            continue
        title = ch_head or h_text
        body = [b[1] for b in paras if norm_key(b[2]) != norm_key(title)]
        if pending_vol:
            vols.append([len(chapters) + 1, pending_vol[0], pending_vol[1]])
            pending_vol = None
        chapters.append({'title': title, 'paras': body, 'src': name})
    return chapters, vols, intro, skipped


# ---------------------------------------------------------------- write
CHAPTER_TPL = '''<!doctype html>
<html lang="vi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · {book}</title>
<link rel="stylesheet" href="../reader.css">
<script src="../reader.js"></script>
</head>
<body class="calibre">

  <h1 class="block_" lang="vi">{label}</h1>

  <h2 class="block_" lang="vi">{title}</h2>

{paras}
</body>
</html>
'''


def write_json_js(path, var, obj):
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write('window.%s=%s;' % (var, json.dumps(obj, ensure_ascii=False, separators=(',', ':'))))


def read_json_js(path):
    s = open(path, encoding='utf-8').read().strip()
    return json.loads(s[s.index('=') + 1:].rstrip(';'))


class BuildError(Exception):
    pass


def slugify(s):
    s = unicodedata.normalize('NFD', s.lower()).replace('đ', 'd')
    s = ''.join(c for c in s if unicodedata.category(c) != 'Mn')
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')[:40] or 'truyen'


NUM_RE = re.compile(r'(\s*(?:chương|chapter)\s*)(\d+)', re.I)


def drop_bad_chapters(chapters, vols):
    """Bỏ chương rỗng (chỉ có tiêu đề) và chương trùng y hệt nội dung một chương trước đó.
    Dời mốc quyển cho khớp. Trả về (chapters, vols, danh sách bỏ qua)."""
    keep, dropped, seen, removed_before = [], [], {}, []
    for i, c in enumerate(chapters, 1):
        body = '\n'.join(c['paras'])
        why = None
        if not c.get('missing'):
            if not c['paras']:
                why = 'chương rỗng'
            elif len(body) > 200:
                h = hashlib.md5(body.encode('utf-8')).hexdigest()
                if h in seen:
                    why = 'trùng nội dung với "%s"' % seen[h]
                else:
                    seen[h] = c['title']
        if why:
            dropped.append((c['src'], why, c['title']))
            removed_before.append(i)
        else:
            keep.append(c)
    if removed_before:
        new_vols = []
        for v in vols:
            s = v[0] - bisect.bisect_left(removed_before, v[0])
            if not new_vols or new_vols[-1][0] != s:
                new_vols.append([s] + v[1:])
        vols = [v for v in new_vols if v[0] <= len(keep)]
    return keep, vols, dropped


def fix_numbers(chapters, win=5):
    """Sửa số chương "lạc" trong tiêu đề: số lệch so với nhịp đánh số của ~10 chương xung quanh
    (vd ...100, 72, 102...). Chỗ nhảy số thật (cả đoạn sau cùng lệch) được giữ nguyên.
    Sửa tại chỗ, trả về [[vị trí, số cũ, số mới], …]."""
    nums = []
    for c in chapters:
        m = NUM_RE.match(c['title'])
        nums.append(int(m.group(2)) if m else None)
    offs = [(k - i) if k is not None else None for i, k in enumerate(nums)]
    fixes = []
    for i, k in enumerate(nums):
        if k is None:
            continue
        around = sorted(o for o in offs[max(0, i - win):i + win + 1] if o is not None)
        if len(around) < 5:
            continue
        med = around[len(around) // 2]
        if offs[i] != med and around.count(med) * 2 > len(around):
            new = i + med
            if new > 0:
                chapters[i]['title'] = NUM_RE.sub(lambda m: m.group(1) + str(new), chapters[i]['title'], count=1)
                fixes.append([i + 1, k, new])
    return fixes


def analyze(src, title=None, author=None, group=100, fix_nums=True):
    """Đọc EPUB → kế hoạch dựng truyện (chưa ghi gì). Phải gọi plan['cleanup']() khi xong."""
    src_dir, meta, spine, cover, tmp = read_epub(src)
    try:
        base = nfc(os.path.splitext(os.path.basename(os.path.normpath(src)))[0])
        fn_title, _, fn_author = base.partition(' - ')
        title = nfc(title or meta['title'] or fn_title)
        author = nfc(author or meta['author'] or fn_author)
        chapters, vols, intro, skipped = extract(spine, title, meta.get('toc_titles'))
        if not chapters:
            raise BuildError('Không tìm thấy chương nào trong EPUB.')
        chapters, vols, dropped = drop_bad_chapters(chapters, vols)
        skipped += dropped
        fixes = fix_numbers(chapters) if fix_nums else []
        n = len(chapters)
        kind = 'quyển'
        if not vols or vols[0][0] != 1:
            if vols:  # có quyển nhưng chương đầu nằm ngoài quyển nào
                vols.insert(0, [1, 'Mở đầu', ''])
            else:
                kind = 'phần'
                vols = [[s_, 'Phần %d' % (i + 1), ''] for i, s_ in enumerate(range(1, n + 1, max(1, group)))]
        # số chương trong tiêu đề nhảy cóc (thường do nguồn đánh số sai — chỉ để cảnh báo)
        jumps, prev = [], None
        for i, c in enumerate(chapters, 1):
            mm = re.match(r'\s*(?:chương|chapter)\s*(\d+)', c['title'], re.I)
            if mm:
                k = int(mm.group(1))
                if prev is not None and k not in (prev, prev + 1):  # lặp số = chương tách phần (1)(2)
                    jumps.append([i, prev, k])
                prev = k
        return {'src': src, 'tmp': tmp, 'cover': cover if cover and os.path.exists(cover) else None,
                'title': title, 'author': author, 'description': nfc(meta['description'] or intro),
                'chapters': chapters, 'vols': vols, 'kind': kind, 'skipped': skipped, 'jumps': jumps, 'fixes': fixes,
                'cleanup': (lambda: shutil.rmtree(tmp, ignore_errors=True)) if tmp else (lambda: None)}
    except Exception:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)
        raise


def report(plan):
    """Tóm tắt kế hoạch dạng dict (JSON được) — dùng cho CLI và server."""
    ch, vols = plan['chapters'], plan['vols']
    starts = [v[0] for v in vols] + [len(ch) + 1]
    return {'title': plan['title'], 'author': plan['author'], 'description': plan['description'],
            'chapters': len(ch), 'paragraphs': sum(len(c['paras']) for c in ch),
            'volKind': plan['kind'], 'vols': [[v[1], v[0], e - 1] for v, e in zip(vols, starts[1:])],
            'first': ch[0]['title'], 'last': ch[-1]['title'], 'hasCover': bool(plan['cover']),
            'missing': [c['title'] for c in ch if c.get('missing')],
            'skipped': [list(x) for x in plan['skipped']], 'jumps': plan['jumps'], 'fixes': plan.get('fixes', []),
            'suggestId': slugify(plan['title'])}


def print_report(r):
    print('Truyện: %s — %s' % (r['title'], r['author'] or '(không rõ tác giả)'))
    print('Chương: %d · %d đoạn · %d %s · cover: %s' % (r['chapters'], r['paragraphs'], len(r['vols']),
                                                       r['volKind'], r['hasCover']))
    for name, a_, b_ in r['vols']:
        print('  %-40s %5d–%d' % (name[:40], a_, b_))
    if r['missing']:
        print('CẢNH BÁO: %d chương thiếu nội dung trong EPUB gốc (sẽ tạo trang giữ chỗ):' % len(r['missing']))
        for t in r['missing']:
            print('   ', t)
    if r.get('fixes'):
        print('Đã sửa %d số chương lạc trong tiêu đề (--keep-numbers để giữ nguyên):' % len(r['fixes']))
        for i, a_, b_ in r['fixes'][:15]:
            print('    vị trí %d: %d → %d' % (i, a_, b_))
    if r['jumps']:
        print('Lưu ý: %d chỗ số chương trong tiêu đề nhảy cóc (do nguồn):' % len(r['jumps']))
        for i, a_, b_ in r['jumps'][:20]:
            print('    vị trí %d: %d → %d' % (i, a_, b_))
    print('Bỏ qua %d tài liệu:' % len(r['skipped']))
    for s_ in r['skipped'][:30]:
        print('  ', tuple(s_))
    print('Chương đầu:', r['first'], '| cuối:', r['last'])


def write_book(plan, book_id, dirname=None, force=False, log=print):
    """Ghi truyện ra đĩa theo plan. Trả về đường dẫn thư mục truyện."""
    if not re.fullmatch(r'[a-z0-9-]+', book_id or ''):
        raise BuildError('Mã truyện chỉ gồm a-z, 0-9, dấu gạch ngang.')
    title, chapters, vols, kind = plan['title'], plan['chapters'], plan['vols'], plan['kind']
    dirname = nfc((dirname or title).strip())
    if not dirname or re.search(r'[\\/:*?"<>|]', dirname) or dirname.startswith(('_', '.')):
        raise BuildError('Tên thư mục không hợp lệ: %r' % dirname)
    dest = os.path.join(BOOKS, dirname)
    data = os.path.join(dest, 'data')
    for b in books():
        m = json.load(open(os.path.join(b, 'data', 'meta.json'), encoding='utf-8'))
        if m['id'] == book_id and os.path.normcase(b) != os.path.normcase(dest):
            raise BuildError('Mã "%s" đã được dùng cho truyện "%s".' % (book_id, m['title']))
    if os.path.exists(data):
        if not force:
            raise BuildError('Thư mục "%s" đã tồn tại — chọn ghi đè nếu muốn thay.' % dirname)
        for e in os.listdir(data):
            if e.isdigit():
                shutil.rmtree(os.path.join(data, e))
    os.makedirs(data, exist_ok=True)
    n = len(chapters)
    starts = [v[0] for v in vols] + [n + 1]
    pad = max(4, len(str(n)))
    for i, ch in enumerate(chapters, 1):
        vi = max(k for k in range(len(vols)) if starts[k] <= i)
        folder = os.path.join(data, str(vi + 1))
        os.makedirs(folder, exist_ok=True)
        label = vols[vi][1] if kind == 'quyển' else title
        paras = '\n\n'.join('  <p class="block_2" lang="vi">%s</p>' % p for p in ch['paras'])
        with open(os.path.join(folder, 'Chapter_%s.html' % str(i).zfill(pad)), 'w',
                  encoding='utf-8', newline='\n') as f:
            f.write(CHAPTER_TPL.format(title=html.escape(ch['title']), book=html.escape(title),
                                       label=html.escape(label), paras=paras))
    write_json_js(os.path.join(data, 'toc.js'), 'TOC', {'vols': vols, 'chs': [c['title'] for c in chapters]})
    cover_name = None
    if plan['cover']:
        ext = os.path.splitext(plan['cover'])[1].lower().replace('.jpeg', '.jpg')
        cover_name = 'cover' + ext
        shutil.copyfile(plan['cover'], os.path.join(data, cover_name))
    old = {}
    mp = os.path.join(data, 'meta.json')
    if os.path.exists(mp):
        old = json.load(open(mp, encoding='utf-8'))
    m = {'id': book_id, 'title': title, 'author': plan['author'], 'description': plan['description'],
         'cover': cover_name, 'chapters': n, 'vols': len(vols), 'volKind': kind, 'pad': pad,
         'added': old.get('added', date.today().isoformat()),
         'source': os.path.basename(os.path.normpath(plan['src']))}
    with open(mp, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(m, f, ensure_ascii=False, indent=2)
    render(dest)
    library()
    log('Xong → %s' % dest)
    return dest


def convert(a):
    try:
        plan = analyze(a.src, a.title, a.author, a.group, not a.keep_numbers)
    except BuildError as e:
        sys.exit(str(e))
    try:
        print_report(report(plan))
        if not a.dry_run:
            write_book(plan, a.id, a.dir, a.force)
    except BuildError as e:
        sys.exit(str(e))
    finally:
        plan['cleanup']()


P_TEXT_RE = re.compile(r'<p class="block_2"[^>]*>(.*?)</p>', re.S)


def write_text_index(book_dir):
    """Chỉ mục tìm kiếm tĩnh cho ô "Nội dung truyện" khi không có server (web tĩnh / mở file trực tiếp):
    data/text/<quyển>.js = NCText(quyển, "base64(gzip(JSON [[chương, văn bản], …]))").
    Nạp bằng <script> nên chạy cả trên file://; gzip cố định mtime=0 để file không đổi nếu nội dung không đổi."""
    data = os.path.join(book_dir, 'data')
    out = os.path.join(data, 'text')
    vols = {}
    for f in glob.glob(os.path.join(data, '*', 'Chapter_*.html')):
        v = os.path.basename(os.path.dirname(f))
        if not v.isdigit():
            continue
        n = int(re.search(r'(\d+)\.html$', f).group(1))
        src = open(f, encoding='utf-8').read()
        text = '\n'.join(nfc(html.unescape(re.sub(r'<[^>]+>', '', x))).strip() for x in P_TEXT_RE.findall(src))
        vols.setdefault(int(v), []).append([n, text])
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    size = 0
    for v, chs in vols.items():
        chs.sort()
        raw = json.dumps(chs, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
        b64 = base64.b64encode(gzip.compress(raw, 9, mtime=0)).decode('ascii')
        with open(os.path.join(out, '%d.js' % v), 'w', encoding='ascii', newline='\n') as fh:
            fh.write('NCText(%d,"%s");' % (v, b64))
        size += len(b64)
    return size


def render(book_dir):
    data = os.path.join(book_dir, 'data')
    m = json.load(open(os.path.join(data, 'meta.json'), encoding='utf-8'))
    toc = read_json_js(os.path.join(data, 'toc.js'))
    write_json_js(os.path.join(data, 'toc.js'), 'TOC', toc)  # chuẩn hoá tên biến
    n = len(toc['chs'])
    cfg = {'id': m['id'], 'title': m['title'], 'volStart': [v[0] for v in toc['vols']], 'last': n,
           'pad': m.get('pad', 4)}
    js = open(os.path.join(TPL, 'reader.js'), encoding='utf-8').read()
    js = re.sub(r'/\*__BOOK__\*/.*?/\*__END__\*/',
                lambda _: '/*__BOOK__*/' + json.dumps(cfg, ensure_ascii=False) + '/*__END__*/', js)
    open(os.path.join(data, 'reader.js'), 'w', encoding='utf-8', newline='\n').write(js)
    shutil.copyfile(os.path.join(TPL, 'reader.css'), os.path.join(data, 'reader.css'))

    parts = [m['author']] if m.get('author') else []
    if m.get('volKind', 'quyển') == 'quyển' and len(toc['vols']) > 1:
        parts.append('%d quyển' % len(toc['vols']))
    parts.append('%d chương' % n)
    desc = m.get('description') or ''
    page = open(os.path.join(TPL, 'book_index.html'), encoding='utf-8').read()
    page = (page.replace('{{TITLE}}', html.escape(m['title']))
                .replace('{{SUBTITLE}}', html.escape(' · '.join(parts)))
                .replace('{{COVER}}', m.get('cover') or 'cover.jpg')
                .replace('{{DESC}}', '  <p class="desc clamp" title="Bấm để mở rộng">%s</p>\n' % html.escape(desc)
                         if desc else ''))
    open(os.path.join(book_dir, 'index.html'), 'w', encoding='utf-8', newline='\n').write(page)
    m['chapters'] = n
    m['vols'] = len(toc['vols'])
    with open(os.path.join(data, 'meta.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(m, f, ensure_ascii=False, indent=2)
    kb = write_text_index(book_dir) // 1024
    print('render:', os.path.basename(book_dir), '·', n, 'chương · chỉ mục tìm kiếm %d KB' % kb)


def books():
    if not os.path.isdir(BOOKS):
        return
    for d in sorted(os.listdir(BOOKS)):
        if os.path.isfile(os.path.join(BOOKS, d, 'data', 'meta.json')):
            yield os.path.join(BOOKS, d)


def library():
    out = []
    for b in books():
        m = json.load(open(os.path.join(b, 'data', 'meta.json'), encoding='utf-8'))
        d = os.path.basename(b)
        toc = read_json_js(os.path.join(b, 'data', 'toc.js'))
        out.append({'dir': d, 'id': m['id'], 'title': m['title'], 'author': m.get('author', ''),
                    'cover': m.get('cover'), 'chapters': m['chapters'], 'vols': m['vols'],
                    'volKind': m.get('volKind', 'quyển'), 'description': m.get('description', ''),
                    'added': m.get('added', ''), 'pad': m.get('pad', 4),
                    'volStart': [v[0] for v in toc['vols']]})
    os.makedirs(BOOKS, exist_ok=True)
    write_json_js(os.path.join(BOOKS, 'library.js'), 'LIBRARY', out)
    print('library.js:', len(out), 'truyện')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    c = sub.add_parser('convert')
    c.add_argument('src')
    c.add_argument('--id', required=True, help='mã ngắn, ASCII, duy nhất (vd: qacn) — dùng làm khoá localStorage')
    c.add_argument('--dir', help='tên thư mục đích trong c:\\Truyen (mặc định = tên truyện)')
    c.add_argument('--title')
    c.add_argument('--author')
    c.add_argument('--group', type=int, default=100, help='số chương mỗi phần khi EPUB không chia quyển')
    c.add_argument('--force', action='store_true')
    c.add_argument('--keep-numbers', action='store_true', help='không sửa số chương lạc trong tiêu đề')
    c.add_argument('--dry-run', action='store_true')
    r = sub.add_parser('render')
    r.add_argument('dirs', nargs='*')
    sub.add_parser('library')
    a = ap.parse_args()
    if a.cmd == 'convert':
        convert(a)
    elif a.cmd == 'render':
        for d in (a.dirs or list(books())):
            render(os.path.abspath(d))
        library()
    else:
        library()


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
