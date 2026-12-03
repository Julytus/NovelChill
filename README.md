# NovelChill — thư viện đọc truyện offline

Thư viện đọc truyện chữ dùng các trang HTML tĩnh, không cần CDN. Chạy được trên máy tính mà không cần internet,
và đưa lên web được.
Thêm truyện bằng cách kéo thả file **EPUB**: chương được tự tách, watermark / quảng cáo được lọc, số chương sai được sửa,
và mọi truyện có chung một giao diện đọc.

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
- Thêm truyện bằng cách kéo thả EPUB. Trước khi nhập có báo cáo: số chương, chương thiếu, chương trùng, số chương bị sửa.
- Sửa tên / tác giả / giới thiệu. Xoá truyện thì truyện được chuyển vào thùng rác `_goc\_da_xoa`, không xoá hẳn.

**Đọc dễ, đỡ mỏi mắt**
- 6 giao diện: Tự động, Sáng, Giấy, Xanh lá, Tối dịu, Tối.
- Thanh trượt **ánh sáng ấm** (lọc ánh sáng xanh) và **giảm độ sáng** ngay trong trang.
- Chỉnh được cỡ chữ, phông chữ (5 phông có hỗ trợ tiếng Việt), giãn dòng, cách đoạn, căn lề và độ rộng cột.
- **Nhắc nghỉ mắt** sau 20 / 30 / 45 phút đọc liên tục, có màn đếm ngược 20 giây.

**Đọc tiện**
- **Đọc liền mạch**: cuộn hết chương thì chương sau tự nối vào.
- **Tự cuộn** có chỉnh tốc độ, giữ màn hình sáng. Phím Space để lật trang.
- Trên điện thoại: chạm mép trái/phải để lật trang, chạm giữa để ẩn/hiện thanh, vuốt ngang để đổi chương.
- Tự nhớ chương và vị trí đang đọc của từng truyện.
- **Đánh dấu & ghi chú**: bôi đen chữ hoặc bấm 🔖, xem lại trong mục lục.
- **Tìm chữ trong cả truyện** (vd tên nhân vật). Kết quả có trích đoạn, bấm vào sẽ mở đúng chỗ và tô sáng.
- **Đọc trên điện thoại cùng wifi** ở chế độ chỉ đọc.

## Dùng trên máy tính

Máy cần cài sẵn **Python 3.8+** (tải tại [python.org](https://www.python.org/downloads/); lúc cài nhớ tích ô *Add Python to PATH*).

1. Bấm đúp **`Mở thư viện.bat`**. Trình duyệt tự mở thư viện.
2. Lần đầu chạy, nếu Windows hỏi về tường lửa thì chọn cho phép trên mạng **Riêng tư (Private)**. Bước này cần để điện thoại vào đọc được.
3. Giữ cửa sổ đen (server) mở trong lúc đọc. Đóng cửa sổ đó là tắt thư viện.

Nếu không muốn chạy server, mở thẳng `index.html` vẫn đọc và tìm trong nội dung được bình thường. Khi đó không thêm truyện được,
và đọc liền mạch chuyển thành "cuộn tiếp ở cuối trang để sang chương sau".

### Thêm truyện
1. Bấm **Thêm truyện** (phím `N`), hoặc kéo file `.epub` thả vào trang thư viện.
2. Xem báo cáo: số chương, chương đầu / cuối, chương thiếu, chương trùng.
3. Sửa tên / tác giả nếu cần, rồi bấm **Thêm vào thư viện**.

Muốn sửa hoặc xoá một truyện: bấm vào bìa truyện trong thư viện, ở cuối hộp chi tiết có nút **Sửa thông tin** và **Xoá khỏi thư viện**.

### Đọc trên điện thoại (cùng wifi)
Điện thoại và máy tính phải cùng một wifi. Trên điện thoại, mở địa chỉ ghi ở chân trang thư viện (dạng `http://192.168.x.x:8765`).

Điện thoại chỉ được đọc. Thêm / sửa / xoá truyện chỉ làm được trên chính máy tính đang mở thư viện.

## Đưa lên web bằng Vercel (miễn phí)

Sau khi đưa lên web, đọc được ở mọi nơi bằng một đường link, kể cả khi máy tính tắt.
Bản web **chỉ đọc**, nhưng vẫn có đầy đủ tính năng đọc: đọc liền mạch, cài đặt, đánh dấu, tìm trong nội dung.

### 1. Đưa thư viện lên GitHub
1. Tạo tài khoản [GitHub](https://github.com) và cài [GitHub Desktop](https://desktop.github.com).
2. Trong GitHub Desktop: **File → Add local repository** → chọn thư mục thư viện.
   Nếu thư mục chưa phải repository, chọn **create a repository** khi được hỏi.
3. Bấm **Publish repository**. Có thể để **Private**, Vercel vẫn đọc được.

Thư mục `_goc` (chứa EPUB gốc) đã được loại trong `.gitignore`, nên không bị đưa lên.

### 2. Tạo trang trên Vercel
1. Vào [vercel.com](https://vercel.com) → **Sign Up** → chọn **Continue with GitHub**. Gói **Hobby** là gói miễn phí.
2. Bấm **Add New… → Project**. Ở dòng repository thư viện, bấm **Import**.
3. Giữ nguyên mọi tuỳ chọn: **Framework Preset** để *Other*, không cần Build Command.
4. Bấm **Deploy** và chờ khoảng 1–2 phút. Xong, Vercel cấp một địa chỉ dạng `ten-du-an.vercel.app`.

Repo đã có sẵn `vercel.json` và `.vercelignore`, nên công cụ, ảnh demo và tài liệu không bị đưa lên web.

### 3. Cập nhật truyện mới lên web
1. Thêm truyện trên máy như bình thường (mục [Thêm truyện](#thêm-truyện)).
2. Mở GitHub Desktop: ô **Summary** ghi vài chữ (vd "Thêm truyện X") → **Commit to main** → **Push origin**.
3. Vercel tự cập nhật trang sau khoảng 1–2 phút.

### 4. Gắn tên miền riêng (không bắt buộc)
Ví dụ gắn `truyen.tenmien.com`, với tên miền đang quản lý DNS trên Cloudflare:

1. **Vercel:** vào project → **Settings → Domains** → **Add Existing** → gõ `truyen.tenmien.com` → **Save**.
   Dòng tên miền hiện *Invalid Configuration* kèm một bản ghi `CNAME`, có giá trị dạng `xxxx.vercel-dns-0xx.com`.
2. **Cloudflare:** vào **DNS → Records → Add record** và điền:
   - **Type** `CNAME`, **Name** `truyen`.
   - **Target**: giá trị Vercel vừa đưa, *không* điền lại tên miền của bạn.
   - **Proxy status** gạt **tắt** (đám mây xám, *DNS only*). Nếu để proxy bật, Vercel báo *Proxy Detected*.
3. Quay lại Vercel, bấm nút làm mới ↻. Khi hiện dấu tick xanh, HTTPS được cấp tự động.

Nếu trang đã có dấu tick xanh mà máy vẫn báo "không tìm thấy trang": máy đã lưu kết quả cũ từ lúc tên miền chưa trỏ.
Đợi khoảng 30 phút, hoặc tắt VPN, hoặc thử bằng điện thoại dùng 4G.

### Lưu ý về gói miễn phí
- Không có hạn dùng. Gói Hobby cho 100 GB băng thông mỗi tháng, dư cho đọc cá nhân.
  Nếu chia sẻ link rộng rãi và vượt mức, trang sẽ bị tạm dừng đến hết chu kỳ 30 ngày.
- Gói Hobby chỉ dùng cho mục đích cá nhân, phi thương mại.

## Phím tắt

| Ở đâu | Phím |
|---|---|
| Thư viện | `/` tìm · `D` sáng/tối · `N` thêm truyện |
| Mục lục | `/` tìm · `L` về thư viện |
| Trang đọc | `←/→` đổi chương · `Space` lật trang · `A` tự cuộn (`↑/↓` tốc độ) · `B` đánh dấu · `+/−` cỡ chữ · `D` sáng/tối · `M` mục lục |

## Lưu ý

Nội dung truyện trong `truyen/` thuộc bản quyền của tác giả và nhóm dịch, chỉ dùng để đọc cá nhân.
Tiến độ đọc, đánh dấu và cài đặt được lưu trong trình duyệt (localStorage), nên mỗi thiết bị có dữ liệu riêng.
