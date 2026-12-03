# NovelChill — thư viện đọc truyện offline

Thư viện đọc truyện chữ chạy hoàn toàn trên máy: các trang HTML tĩnh, không cần internet, không CDN.
Thêm truyện bằng cách kéo thả file **EPUB**. Script tự tách chương, lọc watermark / quảng cáo, sửa số chương sai
và dựng giao diện đọc thống nhất cho mọi truyện.

![Thư viện](docs/screenshots/01-thu-vien.png)

## Ảnh demo

| Đọc truyện + bảng cài đặt | Mục lục, đánh dấu & ghi chú |
|---|---|
| ![Đọc truyện](docs/screenshots/02-doc-cai-dat.png) | ![Mục lục](docs/screenshots/03-muc-luc-danh-dau.png) |

| Tìm chữ trong toàn bộ truyện (gõ không dấu cũng được) |
|---|
| ![Tìm nội dung](docs/screenshots/04-tim-noi-dung.png) |

| Điện thoại · Tối dịu | Điện thoại · Xanh lá + lọc ánh sáng xanh |
|---|---|
| <img src="docs/screenshots/05-dien-thoai-toi-diu.png" width="320"> | <img src="docs/screenshots/06-dien-thoai-xanh-loc-am.png" width="320"> |

## Tính năng

**Thư viện**
- Lưới bìa sách, khối "Đọc tiếp" cho truyện đọc gần nhất, tab *Đang đọc / Chưa đọc / Đã đọc xong*, tìm và sắp xếp.
- Thêm truyện từ EPUB ngay trên giao diện (kéo thả). Trước khi nhập có báo cáo: số chương, chương thiếu, chương trùng, số chương bị sửa.
- Sửa tên / tác giả / giới thiệu, xoá truyện (chuyển vào thùng rác `_goc\_da_xoa`, không xoá hẳn).

**Đọc dễ, đỡ mỏi mắt**
- 6 giao diện: Tự động, Sáng, Giấy, Xanh lá, Tối dịu, Tối.
- Thanh trượt **ánh sáng ấm** (lọc ánh sáng xanh) và **giảm độ sáng** ngay trong trang.
- Cỡ chữ, 5 phông chữ có hỗ trợ tiếng Việt, giãn dòng, cách đoạn, căn lề, độ rộng cột.
- **Nhắc nghỉ mắt** sau 20 / 30 / 45 phút đọc liên tục, có màn đếm ngược 20 giây.

**Đọc tiện**
- **Đọc liền mạch**: cuộn hết chương thì chương sau tự nối vào.
- **Tự cuộn** có chỉnh tốc độ, giữ màn hình sáng. Phím Space để lật trang.
- Trên điện thoại: chạm mép trái/phải để lật trang, chạm giữa để ẩn/hiện thanh, vuốt ngang để đổi chương.
- Tự nhớ chương và vị trí đang đọc của từng truyện.
- **Đánh dấu & ghi chú**: bôi đen chữ hoặc bấm 🔖, xem lại trong mục lục.
- **Tìm chữ trong cả truyện** (vd tên nhân vật). Kết quả có trích đoạn, bấm vào sẽ mở đúng chỗ và tô sáng.
- **Đọc trên điện thoại cùng wifi** ở chế độ chỉ đọc.

## Cách dùng

Cần **Python 3.8+**. Không cần cài thêm thư viện nào.

### Windows
Bấm đúp **`Mở thư viện.bat`**. Thư viện tự mở tại http://127.0.0.1:8765.

Lần đầu chạy, nếu Windows hỏi về tường lửa thì chọn cho phép trên mạng **Riêng tư (Private)**. Bước này cần để điện thoại vào đọc được.

### macOS / Linux
```bash
python3 _tools/serve.py --lan
```

### Đọc trên điện thoại
Điện thoại và máy tính phải cùng một wifi. Mở địa chỉ in ở cửa sổ server, hoặc ở chân trang thư viện
(dạng `http://192.168.x.x:8765`).

Điện thoại chỉ được đọc. Thêm / sửa / xoá truyện chỉ làm được trên chính máy tính chạy server.

### Đưa lên web (Vercel / GitHub Pages)
Repo đã có sẵn `vercel.json` và `.vercelignore` (không đưa `_tools`, `docs`, file `.md` lên web), và không cần bước build.
Vào [vercel.com](https://vercel.com) → **Add New → Project → Import** repo này → **Deploy**. Hoặc bật **GitHub Pages** cho nhánh `main`.

Bản web **chỉ đọc**. Mọi thứ khác vẫn chạy: đọc liền mạch, cài đặt, đánh dấu, **tìm trong nội dung**
(dùng chỉ mục tĩnh `data/text/` sinh sẵn khi render).
Muốn thêm truyện: thêm trên máy (bằng `Mở thư viện.bat` hoặc dòng lệnh) → commit → push. Vercel tự cập nhật.

### Không chạy server
Mở thẳng `index.html` vẫn đọc và tìm trong nội dung được bình thường. Khi đó không thêm truyện được, và đọc liền mạch
chuyển thành "cuộn tiếp ở cuối trang để sang chương sau".

## Thêm truyện

**Trên giao diện:** bấm **Thêm truyện** (phím `N`) hoặc kéo file `.epub` vào trang → xem báo cáo → sửa tên / tác giả / mã nếu cần → **Thêm vào thư viện**.

**Bằng dòng lệnh:**
```bash
# chạy thử: chỉ in báo cáo, không ghi gì
python _tools/build_book.py convert "_goc/Tên truyện - Tác giả.epub" --id ma-truyen --dry-run
# chuyển thật
python _tools/build_book.py convert "_goc/Tên truyện - Tác giả.epub" --id ma-truyen
```

Script xử lý được các lỗi hay gặp trong EPUB truyện dịch:
- **Tách chương:** nhận diện chương / quyển / giới thiệu; tự chia "phần" 100 chương nếu EPUB không chia quyển.
- **Lọc nội dung thừa:** bỏ trang mục lục và trang quảng cáo; cắt watermark chèn giữa lời văn (DTV-EBOOK, truyenfull, bachngocsach…).
- **Sửa lỗi nguồn:**
  - Bỏ chương rỗng và chương trùng lặp.
  - Sửa số chương ghi lạc, ví dụ "Chương 72" kẹp giữa chương 100 và 102.
  - Tạo trang giữ chỗ cho chương bị thiếu file.
- **Lấy thông tin:** tác giả lấy từ tên file `Tên truyện - Tác giả.epub` nếu EPUB không ghi.

Sửa giao diện đọc trong `_tools/templates/` rồi chạy `python _tools/build_book.py render` để áp dụng cho mọi truyện.

## Cấu trúc

```
index.html              Trang thư viện
Mở thư viện.bat         Chạy server + mở trình duyệt (Windows)
_tools/
  build_book.py         EPUB → truyện (convert / render / library)
  serve.py              Server cục bộ: thêm / sửa / xoá truyện, tìm nội dung, chia sẻ qua wifi
  templates/            Giao diện đọc (reader.js, reader.css) + mục lục (book_index.html)
truyen/
  library.js            Danh sách truyện (sinh tự động)
  <Tên truyện>/
    index.html          Mục lục
    data/               meta.json, toc.js, cover.jpg, 1/Chapter_0001.html …
_goc/                   EPUB gốc (không đưa lên git)
```

Chi tiết kỹ thuật (format chương, khoá localStorage, quy tắc lọc nội dung, bảo mật server) nằm trong [AGENTS.md](AGENTS.md).

## Phím tắt

| Ở đâu | Phím |
|---|---|
| Thư viện | `/` tìm · `D` sáng/tối · `N` thêm truyện |
| Mục lục | `/` tìm · `L` về thư viện |
| Trang đọc | `←/→` đổi chương · `Space` lật trang · `A` tự cuộn (`↑/↓` tốc độ) · `B` đánh dấu · `+/−` cỡ chữ · `D` sáng/tối · `M` mục lục |

## Lưu ý

Nội dung truyện trong `truyen/` thuộc bản quyền của tác giả và nhóm dịch, chỉ dùng để đọc cá nhân.
Tiến độ đọc, đánh dấu và cài đặt được lưu trong trình duyệt (localStorage), nên mỗi thiết bị có dữ liệu riêng.
