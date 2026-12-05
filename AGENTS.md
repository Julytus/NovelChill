# AGENTS.md — Thư viện truyện tĩnh (c:\Truyen)

Thư viện đọc truyện offline gồm các trang HTML tĩnh. Mọi truyện dùng **cùng một format**, được sinh ra bởi
`_tools/build_book.py` từ EPUB.

Hai cách mở:
- **Chỉ đọc**: mở thẳng `index.html` (file://). Đọc, tìm (tên chương + nội dung qua chỉ mục tĩnh), tiến độ, đánh dấu đều chạy.
  Không thêm/sửa/xoá; "đọc liền mạch" thành "cuộn tiếp ở cuối trang → sang chương sau" (file:// không cho fetch).
- **Đầy đủ**: bấm đúp `Mở thư viện.bat` → `_tools/serve.py --lan` → http://127.0.0.1:8765. Có nút **Thêm truyện**
  (kéo thả EPUB → xem báo cáo phân tích → sửa tên/tác giả/mã/thư mục → nhập), **Sửa thông tin**, **Xoá** (chuyển vào `_goc\_da_xoa`),
  tìm trong nội dung (`/api/search`), đọc liền mạch thật (fetch chương sau rồi nối vào trang).
  Điện thoại cùng wifi vào địa chỉ in ở console / chân trang thư viện — **chỉ đọc** (không thêm/sửa/xoá, không thấy `_tools`, `_goc`).
- **Web tĩnh (Vercel / GitHub Pages)**: repo GitHub `Julytus/NovelChill`; Vercel Import repo, không build (`vercel.json`
  framework null; `.vercelignore` bỏ `_tools`, `_goc`, `docs`, `*.md`, `*.bat`). Chỉ đọc: `/api/ping` 404 → thư viện ghi
  "Bản web — chỉ đọc", ẩn nút thêm truyện. Thêm truyện = convert trên máy → commit → push → Vercel tự deploy.

Tìm trong nội dung (mục lục truyện): có server → `/api/search`; không có → tự tìm trong trình duyệt bằng chỉ mục tĩnh
`data/text/<quyển>.js` = `NCText(quyển, "base64(gzip(JSON [[chương, văn bản], …]))")`, nạp bằng `<script>` (chạy cả file://),
giải nén bằng `DecompressionStream`. Chỉ mục được `render` sinh lại (`write_text_index`) — gzip `mtime=0` nên không đổi nếu nội dung không đổi.

## Tính năng trang đọc (templates/reader.js)

Cài đặt (nút Aa): cỡ chữ, phông (Cambria / Constantia / Palatino / hệ thống / Verdana — **đừng dùng Georgia**: thiếu dấu
tiếng Việt), giãn dòng, cách đoạn, căn lề, độ rộng cột, 6 giao diện (auto/sáng/giấy/xanh lá/tối dịu/tối), ánh sáng ấm
(lớp phủ `#rd-warm` mix-blend multiply), giảm sáng (`#rd-dim`), đọc liền mạch, cử chỉ chạm, tự cuộn, nhắc nghỉ mắt,
xoay trang 90° trái/phải (đọc khi nằm nghiêng — máy tính lẫn điện thoại), toàn màn hình.
- Xoay trang = CSS: `<html class="rd-rot rd-r90|rd-r270">` xoay, `<body>` thành khung cuộn. Mọi chỗ cuộn/đo trong reader.js
  phải đi qua `SY() VH() VW() scrollToY() scrollByY() topOf() toLocal()` — đừng dùng thẳng `window.scrollY`/`innerHeight`/`clientX`.
- Nội dung chương được gói vào `<section class="rd-ch" data-ch=N>`; đọc liền mạch nối thêm section, `history.replaceState`
  đổi URL theo chương đang đọc. Đánh dấu lưu theo chỉ số `<p>` trong section (`:scope > p`) — đổi cách tách đoạn của
  một truyện (convert lại) có thể làm lệch đánh dấu cũ của truyện đó.
- Điện thoại: chạm 28% mép trái/phải = lật trang, chạm giữa = ẩn/hiện thanh, vuốt ngang = đổi chương.
- `#p12` mở chương và nhảy tới đoạn 12; `#q=từ` tô sáng chữ tìm (có dấu → khớp đúng dấu, không dấu → khớp mọi dấu).

## Cấu trúc

```
c:\Truyen\
├─ index.html              Trang thư viện (viết tay). Đọc danh sách truyện từ truyen/library.js; tự phát hiện server qua /api/ping
├─ Mở thư viện.bat         Chạy server cục bộ + mở trình duyệt
├─ AGENTS.md, CLAUDE.md
├─ _tools\
│  ├─ build_book.py        convert / render / library (+ hàm analyze / report / write_book dùng chung với server)
│  ├─ serve.py             Server 127.0.0.1:8765 — static + API: upload, import, cancel, book (sửa meta), delete
│  └─ templates\
│     ├─ reader.js         UI đọc chương (chung mọi truyện; cấu hình truyện được chèn vào /*__BOOK__*/…/*__END__*/)
│     ├─ reader.css        Giao diện đọc (sáng / giấy / tối)
│     └─ book_index.html   Mục lục 1 truyện ({{TITLE}}, {{SUBTITLE}}, {{COVER}}, {{DESC}})
├─ _goc\                   EPUB gốc — chỉ để convert lại khi script cải tiến; đọc không cần, xoá được
└─ truyen\
   ├─ library.js           SINH TỰ ĐỘNG (lệnh `library`) — đừng sửa tay
   └─ <Tên truyện>\
      ├─ index.html        SINH TỰ ĐỘNG — mục lục truyện (nút "Thư viện" → ../../index.html)
      └─ data\
         ├─ meta.json      Thông tin truyện (nguồn sự thật — sửa tay được, xem dưới)
         ├─ toc.js         window.TOC = {vols: [[chương_đầu, "tên quyển", "mô tả"], …], chs: ["tên chương", …]}
         ├─ reader.js, reader.css   SINH TỰ ĐỘNG từ templates
         ├─ cover.jpg
         ├─ text\          SINH TỰ ĐỘNG khi render — chỉ mục tìm kiếm tĩnh (1 file .js mỗi quyển/phần)
         └─ 1\, 2\, …      Mỗi thư mục = 1 quyển/phần (theo thứ tự trong toc.vols)
            └─ Chapter_0001.html   Đánh số liên tục 1..N trên toàn truyện (không reset theo quyển)
```

Truyện hiện có: `Cổ chân nhân` (id `ccn`, 6 quyển), `Quang Âm Chi Ngoại` (id `qacn`, 30 phần × 100 chương),
`Cầu Ma` (id `cau-ma`, 15 phần; EPUB gốc thiếu 6 chương → trang giữ chỗ; 13 chỗ số chương nhảy cóc do nguồn),
`Đại Phụng Đả Canh Nhân` (id `dai-phung-da-canh-nhan`, 2104 chương; nguồn có 1 chương rỗng + 3 chương trùng đã bỏ,
23 số chương lạc đã sửa; đoạn giữa dùng số gốc kiểu "Chương 177 (1)/(2)" và có chỗ đánh số lại từ 1 — đúng theo nguồn).

### Format một chương

```html
<link rel="stylesheet" href="../reader.css">
<script src="../reader.js"></script>
…
<h1 class="block_" lang="vi">Tên quyển (hoặc tên truyện nếu không chia quyển)</h1>
<h2 class="block_" lang="vi">Chương 1: Tên chương</h2>
<p class="block_2" lang="vi">Đoạn văn…</p>
```

Chỉ giữ thẻ inline `b strong i em u sup sub br small`; mọi class/style gốc của EPUB bị bỏ.

### meta.json

```json
{ "id": "qacn", "title": "…", "author": "…", "description": "…", "cover": "cover.jpg",
  "chapters": 2955, "vols": 30, "volKind": "phần", "pad": 4, "added": "YYYY-MM-DD", "source": "file.epub" }
```

- `id`: ASCII ngắn, **duy nhất, không bao giờ đổi** — là khoá localStorage `<id>-reader-last` lưu chương đang đọc.
- `volKind`: `quyển` (EPUB có chia quyển thật) hoặc `phần` (tự chia mỗi `--group` chương). `phần` thì không ghi "N quyển" ở phụ đề.
- `pad`: số chữ số trong tên file chương (≥ 4).
- Sửa `title/author/description` xong → chạy `render` rồi `library`.

### localStorage (dùng chung origin file://)

- `ccn-reader` — cài đặt đọc chung: `fs lh w ps align font theme lightTheme darkTheme warm dim cont tap speed brk rot`.
  Tên cũ, giữ nguyên để không mất cài đặt. Trang thư viện cũng đọc khoá này (theme + lớp lọc ấm/giảm sáng).
- `<id>-reader-last` — `{ch, title, r (tỉ lệ cuộn trong chương), t}`; thư viện dùng để hiện tiến độ và "Đọc gần đây".
- `<id>-marks` — `[{id, ch, p (chỉ số đoạn), q (trích), note, title, t}]` đánh dấu + ghi chú; hiện ở mục lục truyện.
- `reader-break` — `{acc (ms đọc liên tục), last}` cho nhắc nghỉ mắt (nghỉ ≥ 5 phút thì tính lại).
- `library-sort`, `library-tab` — trang thư viện. Mỗi trình duyệt/thiết bị có localStorage riêng (điện thoại ≠ máy tính).

## Thêm truyện mới (quy trình chuẩn)

Người dùng thường gửi EPUB (file `.epub` hoặc thư mục đã giải nén, như bản gốc của Quang Âm Chi Ngoại — calibre, có thể ghép nhiều EPUB con `1/OEBPS`, `2/OEBPS`).

1. **Chạy thử** — chỉ in báo cáo, không ghi gì:
   ```
   python _tools/build_book.py convert "<đường dẫn .epub hoặc thư mục>" --id <mã> --dry-run
   ```
   Kiểm tra: số chương có khớp chương cuối không; quyển/phần chia đúng chưa; danh sách tài liệu bị bỏ qua
   chỉ gồm trang bìa / quảng cáo / giới thiệu; tên chương đầu và cuối hợp lý.
2. **Chuyển thật** (tự render + cập nhật library.js):
   ```
   python _tools/build_book.py convert "<nguồn>" --id <mã> [--dir "Tên thư mục"] [--title …] [--author …] [--group 100]
   ```
   Thư mục đích mặc định = `truyen/<tên truyện>` (chuẩn hoá NFC). Đã tồn tại thì cần `--force` (xoá các thư mục chương cũ, giữ `added`).
3. **Kiểm tra**: đếm `<p class="block_2">` ở đầu ra so với số đoạn trong nguồn; mở thư viện → truyện → 1 chương,
   thử ←/→ qua ranh giới thư mục (vd chương 100 → 101).
4. Chuyển nguồn vào `_goc\` (đừng để EPUB/thư mục giải nén nằm cùng cấp với các truyện).

Python: dùng `python` (không phải `python3`) trên máy này. Khi in tiếng Việt ra console Windows đặt `PYTHONIOENCODING=utf-8`.

### Cách script nhận diện nội dung (sửa `extract()` nếu EPUB lạ)

- Chương: tài liệu trong spine có heading khớp `CH_RE` (`Chương|Chapter|Hồi|Tiết N`), hoặc heading bất kỳ + > 200 ký tự văn bản.
- Quyển: heading khớp `VOL_RE` (`Quyển|Tập|Volume|Q N`). Trang quyển riêng (ít chữ) → mở quyển mới, đoạn văn ngắn trong đó thành mô tả quyển.
- Giới thiệu: heading trùng tên truyện, hoặc tên file chứa `intro / gioi-thieu / van-an` → `description` (nếu OPF không có `dc:description`).
- Không heading, ít chữ (bìa, trang quảng cáo dtv-ebook…) → bỏ qua. Trang có heading "Mục lục" → bỏ qua.
- Đoạn văn lặp lại đúng tiêu đề chương bị bỏ.
- Một `<p>` chứa nhiều đoạn ngăn bằng `<br><br>` (kiểu EPUB của Cầu Ma) → tách thành nhiều đoạn.
- Watermark chèn giữa đoạn ("… mỏi mệt. Đọc Truyện Online Tại Truyện FULL", "chấm c.o.m", "xem tại truyenyy.c.o.m") →
  cắt cụm đó, giữ lời văn (`WM_RE` = câu dẫn đã biết `WM_LEADS` + tên trang `WM_SITES`).
- Đoạn ngắn (< 150 ký tự) khớp `JUNK_RE` (DTV-EBOOK, bachngocsach, link trơn…) → bỏ. Lời nhắn chống sao chép / quảng cáo
  của nhóm dịch (`AD_RE`) → bỏ dù dài. **Sau khi convert truyện mới, quét lại** tìm `http|www.|.vn|.com|c.o.m|tên trang`
  trong đầu ra (hoặc dùng ô "Nội dung truyện" khi chạy server) — gặp mẫu mới thì thêm vào các regex trên rồi convert lại.
- File trong spine bị thiếu trong EPUB → nếu toc.ncx/nav có tên chương thì tạo trang giữ chỗ "(Chương này bị thiếu…)".
- Tác giả: `dc:creator`, không có thì lấy từ tên file dạng `Tên truyện - Tác giả.epub`.
- Trang có > nửa đoạn là tên chương (danh sách mục lục) → bỏ qua.
- Chương rỗng (chỉ có tiêu đề) và chương trùng y hệt nội dung chương trước → bỏ (`drop_bad_chapters`).
- Số chương "lạc" trong tiêu đề (lệch so với nhịp ±5 chương xung quanh, vd …100, 72, 102…) → sửa theo vị trí (`fix_numbers`);
  chỗ nhảy số thật (cả đoạn sau cùng lệch) giữ nguyên. Tắt bằng `--keep-numbers`.
- Báo cáo cảnh báo chỗ số chương còn nhảy cóc (bỏ qua số lặp kiểu "Chương 74 (1)", "Chương 74 (2)") — chỉ thông tin.

Nếu EPUB không chia quyển nhưng người dùng biết mốc quyển thật: sửa `toc.js` → `vols` **và** di chuyển file chương vào đúng
thư mục `data/<số quyển>/` (thư mục phải khớp thứ tự `vols`), đổi `volKind` thành `quyển`, rồi `render`. Cách dễ hơn: thêm cờ vào script.

## Sửa giao diện

- Sửa giao diện đọc / mục lục: sửa file trong `_tools/templates/`, rồi `python _tools/build_book.py render` (render lại **mọi** truyện).
  Không sửa trực tiếp `*/data/reader.js`, `*/data/reader.css`, `*/index.html` — sẽ bị ghi đè.
- Trang thư viện `index.html` ở gốc là file viết tay; theme của nó lấy từ khoá `ccn-reader`, token màu chép từ `reader.css` —
  đổi màu ở reader.css thì đổi cả ở đây.
- Không sửa hàng loạt file chương trừ khi thật cần; nội dung chương chỉ được sinh lại bằng `convert --force`
  (Cổ Chân Nhân không có nguồn EPUB trong `_goc\`, **không** convert lại được — chỉ render).

## Quy ước

- Tên thư mục/file luôn NFC (Windows có thể có tên NFD trông giống hệt — `cd` sẽ lỗi; dùng glob hoặc Python để tìm).
- Không dùng thư viện ngoài / CDN — trang phải chạy offline.
- Server: không `--lan` thì chỉ nghe 127.0.0.1; có `--lan` thì nghe 0.0.0.0 nhưng máy khác chỉ GET được `/`, `/index.html`,
  `/truyen/…`, `/api/ping|search` (kiểm tra sau `normpath`). POST chỉ nhận từ 127.0.0.1 và Origin = chính server; `dir` trong API luôn được đối chiếu với danh sách truyện
  (không nhận đường dẫn tự do). `/api/search` giữ văn bản 1 truyện gần nhất trong bộ nhớ (lần đầu ~1–4 giây). File upload lưu vào `_goc\` (huỷ thì xoá; tải lại file y hệt file đã có thì dùng lại). Xoá truyện = chuyển thư mục, không xoá hẳn.
- Phím tắt: thư viện `/` tìm, `D` sáng/tối, `N` thêm truyện · mục lục `/` tìm, `L` về thư viện · chương `←/→` đổi chương,
  `Space`/`Shift+Space` lật trang, `A` tự cuộn (`↑/↓` tốc độ), `B` đánh dấu đoạn đang đọc, `R` xoay trang (phải → trái → thường), `M` mục lục, `+/-` cỡ chữ, `D` sáng/tối, `Esc` đóng.
