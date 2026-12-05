/* Reader UI — cài đặt chữ / màu / lọc ánh sáng xanh, đọc liền mạch, tự cuộn, cử chỉ chạm, đánh dấu + ghi chú,
   nhắc nghỉ mắt, nhớ vị trí đọc.
   File này được sinh từ _tools/templates/reader.js — đừng sửa trực tiếp, sửa template rồi chạy lại build. */
(function () {
  var BOOK = /*__BOOK__*/{"id": "qacn", "title": "Quang Âm Chi Ngoại", "volStart": [1, 101, 201, 301, 401, 501, 601, 701, 801, 901, 1001, 1101, 1201, 1301, 1401, 1501, 1601, 1701, 1801, 1901, 2001, 2101, 2201, 2301, 2401, 2501, 2601, 2701, 2801, 2901], "last": 2955, "pad": 4}/*__END__*/;
  window.BOOK = BOOK;
  var KEY = 'ccn-reader';                  // cài đặt hiển thị: dùng chung cho mọi truyện
  var LAST_KEY = BOOK.id + '-reader-last'; // chương đang đọc: riêng từng truyện
  var MARK_KEY = BOOK.id + '-marks';       // đánh dấu + ghi chú: riêng từng truyện
  var BRK_KEY = 'reader-break';            // thời gian đọc liên tục (nhắc nghỉ mắt)
  var VOL_START = BOOK.volStart;           // chương đầu mỗi quyển (= mỗi thư mục con)
  var LAST = BOOK.last;
  var DEF = { fs: 20, lh: 1.75, theme: 'auto', font: 'serif', w: 680, ps: 1, align: 'justify',
              warm: 0, dim: 0, cont: true, tap: true, speed: 40, brk: 30, rot: 0, lightTheme: 'light', darkTheme: 'dark' };
  var DARK = { dark: 1, dim: 1 };

  function load() {
    try { return Object.assign({}, DEF, JSON.parse(localStorage.getItem(KEY) || '{}')); }
    catch (e) { return Object.assign({}, DEF); }
  }
  function save(s) { try { localStorage.setItem(KEY, JSON.stringify(s)); } catch (e) {} }

  var S = load();
  var root = document.documentElement;
  var mq = window.matchMedia ? window.matchMedia('(prefers-color-scheme: dark)') : null;

  function layer(id) {
    var d = document.getElementById(id);
    if (!d) { d = document.createElement('div'); d.id = id; d.className = 'rd-filter'; root.appendChild(d); }
    return d;
  }
  function curTheme() { return S.theme === 'auto' ? (mq && mq.matches ? 'dark' : 'light') : S.theme; }
  function apply() {
    var t = curTheme();
    root.setAttribute('data-theme', t);
    root.setAttribute('data-font', S.font);
    root.setAttribute('data-align', S.align);
    root.style.setProperty('--fs', S.fs + 'px');
    root.style.setProperty('--lh', S.lh);
    root.style.setProperty('--w', S.w + 'px');
    root.style.setProperty('--ps', S.ps + 'em');
    root.style.colorScheme = DARK[t] ? 'dark' : 'light';
    // Xoay cả trang 90° (đọc khi nằm nghiêng) — CSS xoay <html>, <body> thành khung cuộn
    root.classList.toggle('rd-rot', S.rot === 90 || S.rot === 270);
    root.classList.toggle('rd-r90', S.rot === 90);
    root.classList.toggle('rd-r270', S.rot === 270);
    var w = layer('rd-warm'), d = layer('rd-dim');
    w.style.background = 'rgba(255,150,40,' + (S.warm / 100 * 0.42).toFixed(3) + ')';
    w.style.display = S.warm > 0 ? 'block' : 'none';
    d.style.background = 'rgba(0,0,0,' + (S.dim / 100 * 0.65).toFixed(3) + ')';
    d.style.display = S.dim > 0 ? 'block' : 'none';
  }
  function toggleTheme() {
    S.theme = DARK[curTheme()] ? (S.lightTheme || 'light') : (S.darkTheme || 'dark');
    apply(); save(S);
  }
  apply(); // chạy ngay trong <head> để không bị nháy màu
  if (mq && mq.addEventListener) mq.addEventListener('change', function () { if (S.theme === 'auto') apply(); });

  // ---- Xác định chương hiện tại ----
  var m = location.pathname.match(/\/(\d+)\/Chapter_(\d+)\.html$/);
  var ch = m ? parseInt(m[2], 10) : 0;
  function volOf(n) { for (var i = VOL_START.length - 1; i >= 0; i--) if (n >= VOL_START[i]) return i + 1; return 1; }
  function pad(n) { n = String(n); while (n.length < BOOK.pad) n = '0' + n; return n; }
  function href(n) { return '../' + volOf(n) + '/Chapter_' + pad(n) + '.html'; }

  function getMarks() { try { return JSON.parse(localStorage.getItem(MARK_KEY) || '[]'); } catch (e) { return []; } }
  function setMarks(a) { try { localStorage.setItem(MARK_KEY, JSON.stringify(a)); } catch (e) {} }

  // so khớp không phân biệt dấu: mỗi ký tự → 1 ký tự (giữ nguyên vị trí để tô sáng)
  var FOLD = {};
  function fold(s) {
    var o = '';
    for (var i = 0; i < s.length; i++) {
      var c = s[i], f = FOLD[c];
      if (f === undefined) {
        f = (c === 'đ' || c === 'Đ') ? 'd' : c.normalize('NFD')[0].toLowerCase();
        if (f.length !== 1) f = c;
        FOLD[c] = f;
      }
      o += f;
    }
    return o;
  }
  function hasAccent(q) { return /[đĐ]/.test(q) || q.normalize('NFD') !== q.normalize('NFD').replace(/[̀-ͯ]/g, ''); }

  window.Reader = window.CCNReader = {
    settings: S, apply: apply, save: function () { save(S); }, toggleTheme: toggleTheme, href: href,
    lastKey: LAST_KEY, markKey: MARK_KEY, getMarks: getMarks, setMarks: setMarks, book: BOOK, fold: fold, hasAccent: hasAccent
  };
  if (!ch) return;

  var ICON = {
    list: '<svg viewBox="0 0 24 24"><path d="M4 6h16M4 12h16M4 18h10"/></svg>',
    left: '<svg viewBox="0 0 24 24"><path d="M15 18l-6-6 6-6"/></svg>',
    right: '<svg viewBox="0 0 24 24"><path d="M9 18l6-6-6-6"/></svg>',
    aa: '<svg viewBox="0 0 24 24"><path d="M3 19l5-14 5 14M5 14h6M15 19l3.5-9 3.5 9M16.2 16h4.6"/></svg>',
    moon: '<svg viewBox="0 0 24 24"><path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z"/></svg>',
    mark: '<svg viewBox="0 0 24 24"><path d="M6 4h12v17l-6-4-6 4z"/></svg>',
    play: '<svg viewBox="0 0 24 24"><path d="M12 5v14M6 13l6 6 6-6"/></svg>'
  };

  function el(tag, cls, html) { var e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  // Cuộn trừu tượng: bình thường cuộn window; khi xoay trang thì <body> là khung cuộn, toạ độ "dọc" là trục của trang.
  function rot() { return root.classList.contains('rd-rot'); }
  function SY() { return rot() ? document.body.scrollTop : window.scrollY; }
  function VH() { return rot() ? document.body.clientHeight : innerHeight; }  // chiều cao vùng đọc (theo trục trang)
  function VW() { return rot() ? innerHeight : innerWidth; }
  function scrollToY(y) { if (rot()) document.body.scrollTop = y; else window.scrollTo(0, y); }
  function scrollByY(d, smooth) {
    var o = { top: d, behavior: smooth ? 'smooth' : 'auto' };
    if (rot()) document.body.scrollBy(o); else window.scrollBy(o);
  }
  // Toạ độ màn hình (clientX/Y) → toạ độ trong trang đã xoay
  function toLocal(x, y) {
    if (S.rot === 90) return { x: y, y: innerWidth - x };
    if (S.rot === 270) return { x: innerHeight - y, y: x };
    return { x: x, y: y };
  }
  function topOf(e) {
    if (!rot()) return e.getBoundingClientRect().top + window.scrollY;
    var y = 0, b = document.body;
    while (e && e !== b) { y += e.offsetTop; e = e.offsetParent; }
    return y;
  }
  function docH() { return rot() ? document.body.scrollHeight : document.documentElement.scrollHeight; }
  function atBottom() { return SY() + VH() >= docH() - 4; }

  function build() {
    var body = document.body;

    // ---- Gói nội dung chương vào <section> (để nối thêm chương sau khi đọc liền mạch) ----
    var first = el('section', 'rd-ch');
    while (body.firstChild) first.appendChild(body.firstChild);
    body.appendChild(first);
    var secs = [];
    function info(sec, n) {
      var h2 = sec.querySelector('h2'), h1 = sec.querySelector('h1');
      sec.setAttribute('data-ch', n);
      return { n: n, el: sec, title: h2 ? h2.textContent.trim() : 'Chương ' + n, vol: h1 ? h1.textContent.trim() : '' };
    }
    secs.push(info(first, ch));
    var cur = null;

    // ---- Thanh trên ----
    var bar = el('div', 'rd-bar');
    bar.innerHTML =
      '<a class="rd-btn" href="../../index.html" title="Mục lục (M)">' + ICON.list + '</a>' +
      '<a class="rd-btn" id="rd-prev" title="Chương trước (←)">' + ICON.left + '</a>' +
      '<div class="rd-title"></div>' +
      '<a class="rd-btn" id="rd-next" title="Chương sau (→)">' + ICON.right + '</a>' +
      '<button class="rd-btn" id="rd-bm" title="Đánh dấu đoạn đang đọc (B)">' + ICON.mark + '</button>' +
      '<button class="rd-btn" id="rd-play" title="Tự cuộn (A)">' + ICON.play + '</button>' +
      '<button class="rd-btn rd-hide-sm" id="rd-theme" title="Đổi sáng/tối (D)">' + ICON.moon + '</button>' +
      '<button class="rd-btn" id="rd-aa" title="Cài đặt đọc">' + ICON.aa + '</button>' +
      '<div class="rd-progress"></div>';
    body.insertBefore(bar, body.firstChild);
    var titleEl = bar.querySelector('.rd-title'), prog = bar.querySelector('.rd-progress');

    var more = el('div', 'rd-more', 'Đang tải chương sau…');
    more.style.display = 'none';
    body.appendChild(more);
    var nav = el('div', 'rd-nav',
      '<a id="rd-p2">‹ Chương trước</a><a class="toc" href="../../index.html" title="Mục lục">' + ICON.list + '</a><a id="rd-n2">Chương sau ›</a>');
    nav.querySelector('.toc svg').setAttribute('class', 'rd-i');
    body.appendChild(nav);
    var hint = el('p', 'rd-hint');
    body.appendChild(hint);

    var canFetch = location.protocol !== 'file:', loading = false, failed = false;
    function fallback() { return !canFetch || failed; }

    function setNav(a, n) {
      if (n >= 1 && n <= LAST) { a.href = href(n); a.classList.remove('disabled'); }
      else { a.removeAttribute('href'); a.classList.add('disabled'); }
    }
    function find(n) { for (var i = 0; i < secs.length; i++) if (secs[i].n === n) return secs[i]; return null; }
    function go(n) {
      if (n < 1 || n > LAST) return;
      var o = find(n);
      if (o) scrollToY(topOf(o.el) - 64);
      else { if (autoOn) try { sessionStorage.setItem('rd-auto', '1'); } catch (e) {} location.href = href(n); }
    }
    function setCur(o, force) {
      if (cur === o && !force) return;
      cur = o;
      titleEl.textContent = o.title;
      document.title = o.title + ' · ' + BOOK.title;
      setNav(bar.querySelector('#rd-prev'), o.n - 1); setNav(bar.querySelector('#rd-next'), o.n + 1);
      setNav(nav.querySelector('#rd-p2'), o.n - 1); setNav(nav.querySelector('#rd-n2'), o.n + 1);
      hint.textContent = S.cont && fallback() && o.n < LAST ? 'Cuộn tiếp ở cuối trang để tự sang chương sau' : '';
      if (location.pathname.slice(-href(o.n).length + 2) !== href(o.n).slice(2)) {
        try { history.replaceState(null, '', href(o.n)); } catch (e) {}
      }
    }
    [['#rd-prev', -1], ['#rd-next', 1]].forEach(function (p) {
      bar.querySelector(p[0]).addEventListener('click', function (e) { e.preventDefault(); go(cur.n + p[1]); });
      nav.querySelector(p[0].replace('rd-prev', 'rd-p2').replace('rd-next', 'rd-n2')).addEventListener('click', function (e) { e.preventDefault(); go(cur.n + p[1]); });
    });
    setCur(secs[0]);

    // ---- Đọc liền mạch: tải chương sau và nối vào cuối trang ----
    function maybeLoad() {
      if (!S.cont || fallback() || loading) return;
      var L = secs[secs.length - 1];
      if (L.n >= LAST || docH() - (SY() + VH()) > VH() * 2) return;
      loading = true; more.style.display = '';
      var n = L.n + 1;
      fetch(href(n)).then(function (r) { if (!r.ok) throw new Error(r.status); return r.text(); }).then(function (t) {
        var d = new DOMParser().parseFromString(t, 'text/html');
        var sec = el('section', 'rd-ch');
        Array.prototype.forEach.call(d.body.children, function (c) {
          if (/^(H1|H2|H3|P|DIV|BLOCKQUOTE)$/.test(c.tagName)) sec.appendChild(document.importNode(c, true));
        });
        var o = info(sec, n);
        if (o.vol && o.vol === L.vol) { var h1 = sec.querySelector('h1'); if (h1) h1.classList.add('rd-same'); }
        body.insertBefore(sec, more);
        secs.push(o); paintMarks(o);
        loading = false; more.style.display = 'none';
        onScroll();
      }).catch(function () { loading = false; failed = true; more.style.display = 'none'; setCur(cur, true); });
    }

    // Chế độ mở file trực tiếp: cuộn tiếp khi đã ở cuối trang → sang chương sau
    var pull = el('div', 'rd-pull', '<i></i><span>Cuộn tiếp để sang chương sau ›</span>'), push = 0, pushT;
    body.appendChild(pull);
    function overscroll(d) {
      if (!S.cont || !fallback() || cur.n >= LAST) return;
      if (!atBottom()) { push = 0; pull.style.opacity = 0; return; }
      push += d;
      pull.style.opacity = 1; pull.firstChild.style.width = Math.min(100, push / 6) + '%';
      clearTimeout(pushT);
      pushT = setTimeout(function () { push = 0; pull.style.opacity = 0; }, 900);
      if (push >= 600) { push = 0; go(cur.n + 1); }
    }
    window.addEventListener('wheel', function (e) { if (e.deltaY > 0) overscroll(Math.min(e.deltaY, 150)); }, { passive: true });
    var tY = null;
    window.addEventListener('touchmove', function (e) {
      var y = toLocal(e.touches[0].clientX, e.touches[0].clientY).y;
      if (tY !== null && tY - y > 0) overscroll((tY - y) * 2.5);
      tY = y;
    }, { passive: true });
    window.addEventListener('touchend', function () { tY = null; }, { passive: true });

    // ---- Đánh dấu + ghi chú ----
    function paras(sec) { return sec.querySelectorAll(':scope > p'); }
    function paintMarks(o) {
      var ps = paras(o.el);
      Array.prototype.forEach.call(ps, function (p) { p.classList.remove('rd-mark', 'rd-has-note'); p.removeAttribute('data-mid'); });
      getMarks().forEach(function (mk) {
        if (mk.ch !== o.n || !ps[mk.p]) return;
        ps[mk.p].classList.add('rd-mark');
        if (mk.note) ps[mk.p].classList.add('rd-has-note');
        ps[mk.p].setAttribute('data-mid', mk.id);
      });
    }
    function secOf(node) {
      var s = node && node.closest && node.closest('.rd-ch');
      for (var i = 0; i < secs.length; i++) if (secs[i].el === s) return secs[i];
      return null;
    }
    function upsertMark(o, pi, q, note) {
      var all = getMarks(), mk = null;
      for (var i = 0; i < all.length; i++) if (all[i].ch === o.n && all[i].p === pi) mk = all[i];
      if (!mk) { mk = { id: Date.now().toString(36), ch: o.n, p: pi, title: o.title, t: Date.now() }; all.push(mk); }
      if (q) mk.q = q.slice(0, 300);
      if (note != null) mk.note = note;
      setMarks(all); paintMarks(o);
      return mk;
    }
    function removeMark(id) {
      setMarks(getMarks().filter(function (x) { return x.id !== id; }));
      secs.forEach(paintMarks);
    }

    var toast = el('div', 'rd-float rd-toast'), toastT;
    function say(msg) {
      toast.innerHTML = esc(msg); toast.classList.add('on');
      clearTimeout(toastT); toastT = setTimeout(function () { toast.classList.remove('on'); }, 1800);
    }

    var pop = el('div', 'rd-float rd-pop');
    var popMark = null, popSec = null, popPi = 0, popQ = '';
    function openPop(o, pi, q) {
      popSec = o; popPi = pi; popQ = q;
      popMark = null;
      getMarks().forEach(function (x) { if (x.ch === o.n && x.p === pi) popMark = x; });
      pop.innerHTML = '<blockquote></blockquote><textarea placeholder="Ghi chú của bạn…"></textarea>' +
        '<div class="row">' + (popMark ? '<button data-p="del" class="sp">Bỏ đánh dấu</button>' : '<span class="sp"></span>') +
        '<button data-p="close">Đóng</button><button class="pri" data-p="save">Lưu</button></div>';
      pop.querySelector('blockquote').textContent = (popMark && popMark.q) || q;
      pop.querySelector('textarea').value = popMark && popMark.note || '';
      pop.classList.add('on');
      setTimeout(function () { pop.querySelector('textarea').focus(); }, 30);
    }
    pop.addEventListener('click', function (e) {
      var b = e.target.closest('button'); if (!b) return;
      var a = b.getAttribute('data-p');
      if (a === 'save') { upsertMark(popSec, popPi, popMark ? null : popQ, pop.querySelector('textarea').value.trim()); say('Đã lưu ghi chú'); }
      if (a === 'del' && popMark) { removeMark(popMark.id); say('Đã bỏ đánh dấu'); }
      pop.classList.remove('on');
    });

    // thanh nổi khi bôi đen chữ
    var selBar = el('div', 'rd-float rd-sel', '<button data-s="mark">🖍 Đánh dấu</button><button data-s="note">✎ Ghi chú</button>');
    var selInfo = null, selT;
    function readSel() {
      var s = window.getSelection();
      if (!s || !s.rangeCount || s.isCollapsed) return null;
      var txt = String(s).trim(); if (!txt) return null;
      var n = s.anchorNode, p = n && (n.nodeType === 1 ? n : n.parentElement);
      p = p && p.closest('p');
      var o = p && secOf(p); if (!o) return null;
      var pi = Array.prototype.indexOf.call(paras(o.el), p); if (pi < 0) return null;
      return { o: o, pi: pi, q: txt, rect: s.getRangeAt(0).getBoundingClientRect() };
    }
    document.addEventListener('selectionchange', function () {
      clearTimeout(selT);
      selT = setTimeout(function () {
        selInfo = readSel();
        if (!selInfo) return selBar.classList.remove('on');
        selBar.classList.add('on');
        var R = selInfo.rect, w = selBar.offsetWidth, h = selBar.offsetHeight;
        var a = toLocal(R.left, R.top), c = toLocal(R.right, R.bottom);
        var r = { left: Math.min(a.x, c.x), right: Math.max(a.x, c.x), top: Math.min(a.y, c.y), bottom: Math.max(a.y, c.y) };
        var y = r.bottom + 10; if (y + h > VH() - 8) y = Math.max(60, r.top - h - 10);
        selBar.style.left = Math.max(8, Math.min(VW() - w - 8, (r.left + r.right) / 2 - w / 2)) + 'px';
        selBar.style.top = y + 'px';
      }, 220);
    });
    selBar.addEventListener('mousedown', function (e) { e.preventDefault(); });
    selBar.addEventListener('click', function (e) {
      var b = e.target.closest('button'); if (!b || !selInfo) return;
      var i = selInfo;
      window.getSelection().removeAllRanges(); selBar.classList.remove('on');
      if (b.getAttribute('data-s') === 'mark') { upsertMark(i.o, i.pi, i.q, null); say('Đã đánh dấu — xem lại trong Mục lục'); }
      else openPop(i.o, i.pi, i.q);
    });

    function topPara() {
      var ps = paras(cur.el);
      for (var i = 0; i < ps.length; i++) if (topOf(ps[i]) + ps[i].offsetHeight - SY() > 70) return i;
      return ps.length ? 0 : -1;
    }
    function bookmarkHere() {
      var pi = topPara(); if (pi < 0) return;
      var p = paras(cur.el)[pi];
      if (p.classList.contains('rd-mark')) return openPop(cur, pi, p.textContent);
      upsertMark(cur, pi, p.textContent.trim(), null);
      say('Đã đánh dấu đoạn đang đọc');
    }
    bar.querySelector('#rd-bm').addEventListener('click', bookmarkHere);

    // ---- Tự cuộn ----
    var autoOn = false, autoPos = 0, autoT = 0, raf = 0, wake = null;
    var auto = el('div', 'rd-float rd-auto',
      '<button data-a="-" title="Chậm hơn (↑)">−</button><span></span><button data-a="+" title="Nhanh hơn (↓)">+</button><button data-a="stop">Dừng</button>');
    function speedText() { auto.querySelector('span').textContent = 'Tốc độ ' + S.speed; var r = panel.querySelector('[data-set="speed"]'); if (r) r.value = S.speed; }
    function lockWake() {
      if (navigator.wakeLock && document.visibilityState === 'visible')
        navigator.wakeLock.request('screen').then(function (w) { wake = w; }).catch(function () {});
    }
    function autoStart() {
      if (autoOn) return;
      autoOn = true; autoPos = SY(); autoT = 0;
      auto.classList.add('on'); bar.classList.add('hide'); bar.querySelector('#rd-play').classList.add('on');
      panel.classList.remove('open'); speedText(); lockWake();
      raf = requestAnimationFrame(step);
    }
    function autoStop() {
      if (!autoOn) return;
      autoOn = false; cancelAnimationFrame(raf);
      auto.classList.remove('on'); bar.querySelector('#rd-play').classList.remove('on');
      if (wake) { wake.release().catch(function () {}); wake = null; }
    }
    function step(t) {
      if (!autoOn) return;
      if (autoT) {
        if (Math.abs(SY() - autoPos) > 4) autoPos = SY(); // người đọc tự cuộn → theo vị trí mới
        autoPos += S.speed * Math.min(100, t - autoT) / 1000;
        scrollToY(autoPos);
        if (atBottom()) {
          if (cur.n >= LAST && !loading) { autoStop(); say('Đã hết truyện'); return; }
          if (!S.cont || fallback()) { go(cur.n + 1); return; }
        }
      }
      autoT = t; raf = requestAnimationFrame(step);
    }
    function speed(d) { S.speed = Math.max(10, Math.min(300, S.speed + d * (S.speed < 60 ? 5 : 10))); save(S); speedText(); }
    auto.addEventListener('click', function (e) {
      var b = e.target.closest('button'); if (!b) return;
      var a = b.getAttribute('data-a');
      if (a === '+') speed(1); else if (a === '-') speed(-1); else autoStop();
    });
    bar.querySelector('#rd-play').addEventListener('click', function () { autoOn ? autoStop() : autoStart(); });
    document.addEventListener('visibilitychange', function () { if (autoOn && document.visibilityState === 'visible') lockWake(); });

    // ---- Bảng cài đặt ----
    function seg(k, opts, cls) {
      return '<div class="rd-seg' + (cls ? ' ' + cls : '') + '">' + opts.map(function (o) {
        return '<button data-set="' + k + '" data-val="' + o[0] + '"' + (o[2] ? ' class="' + o[2] + '"' : '') + '>' + o[1] + '</button>';
      }).join('') + '</div>';
    }
    function row(label, inner, val) {
      return '<div class="rd-row"><div class="rd-label"><span>' + label + '</span>' + (val ? '<span id="' + val + '"></span>' : '') + '</div>' + inner + '</div>';
    }
    var panel = el('div', 'rd-panel');
    panel.innerHTML =
      '<h4>Chữ</h4>' +
      row('Cỡ chữ', '<div class="rd-seg"><button data-act="fs-">A−</button><button data-act="fs0">Mặc định</button><button data-act="fs+">A+</button></div>', 'rd-fsv') +
      row('Phông chữ', seg('font', [['serif', 'Cambria', 'f-serif'], ['constantia', 'Constantia', 'f-constantia'], ['palatino', 'Palatino', 'f-palatino'],
        ['sans', 'Không chân', 'f-sans'], ['verdana', 'Verdana', 'f-verdana']], 'grid3')) +
      row('Giãn dòng', seg('lh', [['1.5', 'Hẹp'], ['1.75', 'Vừa'], ['2.05', 'Rộng'], ['2.4', 'Rất rộng']])) +
      row('Cách đoạn', seg('ps', [['0.4', 'Sát'], ['1', 'Vừa'], ['1.6', 'Thoáng']])) +
      row('Căn lề', seg('align', [['justify', 'Đều hai bên'], ['left', 'Thẳng trái']])) +
      row('Độ rộng cột', seg('w', [['600', 'Hẹp'], ['680', 'Vừa'], ['820', 'Rộng']])) +
      '<h4>Màu &amp; ánh sáng</h4>' +
      row('Giao diện', seg('theme', [['auto', 'Tự động'], ['light', 'Sáng', 'sw-light'], ['sepia', 'Giấy', 'sw-sepia'],
        ['green', 'Xanh lá', 'sw-green'], ['dim', 'Tối dịu', 'sw-dim'], ['dark', 'Tối', 'sw-dark']], 'grid3')) +
      row('Ánh sáng ấm (lọc ánh sáng xanh)', '<input type="range" class="rd-range" data-set="warm" min="0" max="100" step="5">', 'rd-warmv') +
      row('Giảm độ sáng', '<input type="range" class="rd-range" data-set="dim" min="0" max="80" step="5">', 'rd-dimv') +
      '<h4>Đọc</h4>' +
      row('Đọc liền mạch (tự nối chương sau)', seg('cont', [['true', 'Bật'], ['false', 'Tắt']])) +
      row('Chạm mép lật trang · vuốt ngang đổi chương', seg('tap', [['true', 'Bật'], ['false', 'Tắt']])) +
      row('Tự cuộn', '<div class="rd-seg"><button data-act="auto">▶ Bắt đầu tự cuộn</button></div>' +
        '<input type="range" class="rd-range" data-set="speed" min="10" max="300" step="5">', 'rd-speedv') +
      row('Xoay trang (đọc khi nằm nghiêng) · phím R', seg('rot', [['0', 'Không xoay'], ['270', '⟲ Xoay trái'], ['90', '⟳ Xoay phải']])) +
      row('Màn hình', '<div class="rd-seg"><button data-act="full" id="rd-full">⛶ Toàn màn hình</button></div>') +
      row('Nhắc nghỉ mắt sau', seg('brk', [['0', 'Tắt'], ['20', '20 phút'], ['30', '30 phút'], ['45', '45 phút']])) +
      '<div class="rd-keys"><b>←/→</b> đổi chương · <b>Space</b> lật trang · <b>A</b> tự cuộn (<b>↑/↓</b> tốc độ) · ' +
      '<b>B</b> đánh dấu · <b>R</b> xoay trang · <b>+/−</b> cỡ chữ · <b>D</b> sáng/tối · <b>M</b> mục lục. Bôi đen chữ để đánh dấu hoặc ghi chú.</div>';
    body.appendChild(panel);
    [auto, selBar, pop, toast].forEach(function (x) { body.appendChild(x); });

    function parseVal(v) { return v === 'true' ? true : v === 'false' ? false : /^[\d.]+$/.test(v) ? parseFloat(v) : v; }
    function refresh() {
      panel.querySelector('#rd-fsv').textContent = S.fs + 'px';
      panel.querySelector('#rd-warmv').textContent = S.warm + '%';
      panel.querySelector('#rd-dimv').textContent = S.dim + '%';
      panel.querySelector('#rd-speedv').textContent = S.speed + ' px/giây';
      panel.querySelectorAll('button[data-set]').forEach(function (b) {
        b.classList.toggle('on', String(S[b.getAttribute('data-set')]) === String(parseVal(b.getAttribute('data-val'))));
      });
      panel.querySelectorAll('input[data-set]').forEach(function (r) { r.value = S[r.getAttribute('data-set')]; });
    }
    function set(k, v) {
      S[k] = v;
      if (k === 'theme' && v !== 'auto') S[DARK[v] ? 'darkTheme' : 'lightTheme'] = v;
      apply(); save(S); refresh();
      if (k === 'cont') { failed = false; setCur(cur, true); maybeLoad(); }
    }
    function fontSize(d) { set('fs', d === 0 ? DEF.fs : Math.max(14, Math.min(34, S.fs + d))); }

    panel.addEventListener('click', function (e) {
      var b = e.target.closest('button'); if (!b) return;
      var a = b.getAttribute('data-act');
      if (a === 'fs-') fontSize(-1); else if (a === 'fs+') fontSize(1); else if (a === 'fs0') fontSize(0);
      else if (a === 'auto') autoStart();
      else if (a === 'full') fullscreen(!isFull());
      if (b.getAttribute('data-set') === 'rot') return setRot(parseVal(b.getAttribute('data-val')));
      if (b.hasAttribute('data-set')) set(b.getAttribute('data-set'), parseVal(b.getAttribute('data-val')));
    });
    panel.addEventListener('input', function (e) {
      var r = e.target; if (!r.hasAttribute('data-set')) return;
      set(r.getAttribute('data-set'), parseInt(r.value, 10));
      if (autoOn) speedText();
    });
    bar.querySelector('#rd-aa').addEventListener('click', function (e) { e.stopPropagation(); panel.classList.toggle('open'); });
    bar.querySelector('#rd-theme').addEventListener('click', function () { toggleTheme(); refresh(); });
    document.addEventListener('click', function (e) { if (!panel.contains(e.target)) panel.classList.remove('open'); });
    refresh();

    // ---- Xoay trang / toàn màn hình ----
    // Xoay bằng CSS (chạy cả máy tính, iPhone, Android); giữ nguyên đoạn đang đọc khi đổi.
    function setRot(v) {
      var ps = paras(cur.el), p = ps[topPara()], off = p ? topOf(p) - SY() : 0;
      set('rot', v);
      if (p) scrollToY(topOf(p) - Math.min(off, 70));
      lastY = SY(); onScroll();
    }
    var de = document.documentElement;
    function isFull() { return !!(document.fullscreenElement || document.webkitFullscreenElement); }
    function fullscreen(on) {
      try {
        if (on && !isFull()) return Promise.resolve((de.requestFullscreen || de.webkitRequestFullscreen).call(de, { navigationUI: 'hide' })).catch(function () { say('Trình duyệt không hỗ trợ toàn màn hình'); });
        if (!on && isFull()) return Promise.resolve((document.exitFullscreen || document.webkitExitFullscreen).call(document)).catch(function () {});
      } catch (e) { say('Trình duyệt không hỗ trợ toàn màn hình'); }
      return Promise.resolve();
    }
    function fullText() { panel.querySelector('#rd-full').textContent = isFull() ? '⛶ Thoát toàn màn hình' : '⛶ Toàn màn hình'; }
    ['fullscreenchange', 'webkitfullscreenchange'].forEach(function (ev) { document.addEventListener(ev, fullText); });
    fullText();

    // ---- Chạm / vuốt (điện thoại) ----
    function page(d) { scrollByY(d * (VH() - Math.min(90, VH() * 0.15)), true); if (d > 0) overscroll(700); }
    var pd = null, ts = null;
    document.addEventListener('pointerdown', function (e) { pd = { x: e.clientX, y: e.clientY, type: e.pointerType }; }, true);
    document.addEventListener('click', function (e) {
      if (String(window.getSelection()).trim()) return;
      if (e.target.closest('a, button, input, textarea, select, label, .rd-panel, .rd-float, .rd-bar')) return;
      var p = e.target.closest('p.rd-mark');
      if (p) { var o = secOf(p); return openPop(o, Array.prototype.indexOf.call(paras(o.el), p), p.textContent); }
      if (!pd || pd.type !== 'touch' || Math.abs(e.clientX - pd.x) > 10 || Math.abs(e.clientY - pd.y) > 10) return;
      if (pop.classList.contains('on')) return;
      if (autoOn) return autoStop();
      var x = toLocal(e.clientX, e.clientY).x, w = VW();
      if (S.tap && x < w * 0.28) page(-1);
      else if (S.tap && x > w * 0.72) page(1);
      else bar.classList.toggle('hide');
    });
    window.addEventListener('touchstart', function (e) {
      ts = e.touches.length === 1 ? { x: e.touches[0].clientX, y: e.touches[0].clientY, t: Date.now() } : null;
    }, { passive: true });
    window.addEventListener('touchend', function (e) {
      if (!ts || !S.tap) return;
      var t = e.changedTouches[0], a = toLocal(ts.x, ts.y), b = toLocal(t.clientX, t.clientY), dx = b.x - a.x, dy = b.y - a.y;
      if (Date.now() - ts.t < 600 && Math.abs(dx) > 80 && Math.abs(dy) < Math.abs(dx) * 0.5 && !String(window.getSelection()).trim())
        go(cur.n + (dx < 0 ? 1 : -1));
      ts = null;
    }, { passive: true });

    // ---- Phím tắt ----
    document.addEventListener('keydown', function (e) {
      if (e.ctrlKey || e.metaKey || e.altKey || /input|textarea|select/i.test(e.target.tagName)) return;
      var k = e.key;
      if (autoOn && (k === 'ArrowUp' || k === 'ArrowDown')) { e.preventDefault(); return speed(k === 'ArrowDown' ? 1 : -1); }
      if (k === 'ArrowLeft') go(cur.n - 1);
      else if (k === 'ArrowRight') go(cur.n + 1);
      else if (k === ' ' || k === 'PageDown') { e.preventDefault(); page(e.shiftKey ? -1 : 1); }
      else if (k === 'PageUp') { e.preventDefault(); page(-1); }
      else if (k === 'ArrowDown' && atBottom()) overscroll(300);
      else if (rot() && (k === 'ArrowDown' || k === 'ArrowUp')) { e.preventDefault(); scrollByY(k === 'ArrowDown' ? 60 : -60, true); }
      else if (rot() && (k === 'Home' || k === 'End')) { e.preventDefault(); scrollToY(k === 'Home' ? 0 : docH()); }
      else if (k === 'r' || k === 'R') setRot(S.rot === 0 ? 90 : S.rot === 90 ? 270 : 0);
      else if (k === '+' || k === '=') fontSize(1);
      else if (k === '-' || k === '_') fontSize(-1);
      else if (k === 'd' || k === 'D') { toggleTheme(); refresh(); }
      else if (k === 'a' || k === 'A') autoOn ? autoStop() : autoStart();
      else if (k === 'b' || k === 'B') bookmarkHere();
      else if (k === 'm' || k === 'M') location.href = '../../index.html';
      else if (k === 'Escape') { panel.classList.remove('open'); pop.classList.remove('on'); autoStop(); }
    });

    // ---- Cuộn: chương hiện tại, tiến độ, ẩn/hiện thanh, lưu vị trí ----
    var lastY = SY(), ticking = false, saveT;
    function onScroll() {
      var y = SY(), vh = VH(), o = secs[0];
      for (var i = 0; i < secs.length; i++) if (topOf(secs[i].el) <= y + vh * 0.3) o = secs[i];
      setCur(o);
      var top = topOf(o.el), span = o.el.offsetHeight - vh * 0.6;
      var r = span > 0 ? Math.max(0, Math.min(1, (y - top + 70) / span)) : 1;
      prog.style.width = (r * 100) + '%';
      if (y > lastY + 6 && y > 80 && !panel.classList.contains('open')) bar.classList.add('hide');
      else if ((y < lastY - 6 || y < 80) && !autoOn) bar.classList.remove('hide');
      lastY = y; ticking = false;
      clearTimeout(saveT);
      saveT = setTimeout(function () { savePos(o, r); }, 300);
      maybeLoad();
    }
    function scrolled() { if (!ticking) { ticking = true; requestAnimationFrame(onScroll); } }
    window.addEventListener('scroll', scrolled, { passive: true });
    body.addEventListener('scroll', scrolled, { passive: true }); // khi xoay trang, <body> là khung cuộn
    window.addEventListener('resize', onScroll);

    function savePos(o, r) { try { localStorage.setItem(LAST_KEY, JSON.stringify({ ch: o.n, title: o.title, r: r, t: Date.now() })); } catch (e) {} }

    // ---- Nhắc nghỉ mắt ----
    var lastAct = Date.now(), brkShown = false;
    ['scroll', 'keydown', 'pointerdown', 'wheel'].forEach(function (ev) {
      window.addEventListener(ev, function () { lastAct = Date.now(); }, { passive: true });
    });
    function brkGet() { try { return JSON.parse(localStorage.getItem(BRK_KEY) || 'null') || { acc: 0, last: 0 }; } catch (e) { return { acc: 0, last: 0 }; } }
    function brkSet(b) { try { localStorage.setItem(BRK_KEY, JSON.stringify(b)); } catch (e) {} }
    var rest = el('div', 'rd-rest');
    body.appendChild(rest);
    function showBreak(mins) {
      brkShown = true; autoStop();
      toast.innerHTML = '<b>Bạn đã đọc liền ' + mins + ' phút.</b><br>Nghỉ mắt một chút: nhìn ra xa (~6 mét) trong 20 giây.' +
        '<div class="row"><button class="pri" data-b="rest">Nghỉ 20 giây</button><button data-b="later">Để 5 phút nữa</button><button data-b="off">Tắt nhắc</button></div>';
      toast.classList.add('on'); clearTimeout(toastT);
    }
    toast.addEventListener('click', function (e) {
      var b = e.target.closest('button'); if (!b) return;
      var a = b.getAttribute('data-b'), st = brkGet();
      toast.classList.remove('on'); brkShown = false;
      if (a === 'later') { st.acc = Math.max(0, (S.brk - 5) * 60000); brkSet(st); }
      else if (a === 'off') { set('brk', 0); say('Đã tắt nhắc nghỉ — bật lại trong Cài đặt đọc'); }
      else if (a === 'rest') {
        st.acc = 0; brkSet(st);
        var n = 20;
        rest.innerHTML = '<div>Nhìn ra xa, chớp mắt chậm vài lần…</div><b>20</b><button class="rd-btn" style="border:1px solid var(--line)">Bỏ qua</button>';
        rest.classList.add('on');
        var iv = setInterval(function () {
          n--; rest.querySelector('b').textContent = n;
          if (n <= 0) { clearInterval(iv); rest.querySelector('div').textContent = 'Xong! Đọc tiếp nhé.'; rest.querySelector('button').textContent = 'Đọc tiếp'; }
        }, 1000);
        rest.querySelector('button').onclick = function () { clearInterval(iv); rest.classList.remove('on'); };
      }
    });
    setInterval(function () {
      var now = Date.now(), b = brkGet();
      if (now - b.last > 5 * 60000 || (now - lastAct > 5 * 60000 && !autoOn)) b.acc = 0;  // đã nghỉ ≥ 5 phút
      else if (document.visibilityState === 'visible' && (now - lastAct < 120000 || autoOn)) b.acc += Math.min(now - b.last, 30000);
      b.last = now; brkSet(b);
      if (S.brk > 0 && !brkShown && b.acc >= S.brk * 60000) showBreak(Math.round(b.acc / 60000));
    }, 15000);

    // ---- Tìm (#q=…) / nhảy tới đoạn (#p12) / khôi phục vị trí đọc ----
    function highlight(sec, q) {
      q = q.normalize('NFC').trim(); if (!q) return null;
      var exact = hasAccent(q), nq = exact ? q.toLowerCase() : fold(q), firstHit = null, nodes = [], tn;
      var w = document.createTreeWalker(sec, NodeFilter.SHOW_TEXT);
      while ((tn = w.nextNode())) if (tn.parentElement.closest('p')) nodes.push(tn);
      nodes.forEach(function (t) {
        var s = t.nodeValue, hs = exact ? s.toLowerCase() : fold(s), i = hs.indexOf(nq), pos = 0;
        if (i < 0) return;
        var frag = document.createDocumentFragment();
        while (i >= 0) {
          frag.appendChild(document.createTextNode(s.slice(pos, i)));
          var mk = el('mark', 'rd-hit'); mk.textContent = s.slice(i, i + nq.length); frag.appendChild(mk);
          firstHit = firstHit || mk; pos = i + nq.length; i = hs.indexOf(nq, pos);
        }
        frag.appendChild(document.createTextNode(s.slice(pos)));
        t.parentNode.replaceChild(frag, t);
      });
      return firstHit;
    }
    paintMarks(secs[0]);
    var hash = decodeURIComponent(location.hash.slice(1)), target = null;
    if (/^p\d+$/.test(hash)) target = paras(first)[+hash.slice(1)];
    else if (hash.indexOf('q=') === 0) target = highlight(first, hash.slice(2));
    var last = null; try { last = JSON.parse(localStorage.getItem(LAST_KEY) || 'null'); } catch (e) {}
    requestAnimationFrame(function () {
      if (target) {
        scrollToY(topOf(target) - VH() * 0.3);
        (target.tagName === 'P' ? target : target.parentElement).classList.add('rd-flash');
      } else if (last && last.ch === ch && last.r > 0.02) {
        scrollToY(topOf(first) - 70 + last.r * (first.offsetHeight - VH() * 0.6));
      }
      onScroll();
      try { if (sessionStorage.getItem('rd-auto')) { sessionStorage.removeItem('rd-auto'); setTimeout(autoStart, 500); } } catch (e) {}
    });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', build); else build();
})();
