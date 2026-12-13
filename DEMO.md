# Demo SSH thật và bằng chứng hệ thống

## Mục tiêu và tình trạng

Demo cho thấy Gateway xử lý các kết nối SSH trong lab và Agent phân tích hành vi từ phiên quan sát được. Khi quay, ưu tiên **hai kết nối SSH thật có mã khác nhau**, **mốc Agent ghim IP**, và **phiên Cowrie tương ứng**.

| Hạng mục | Bằng chứng đã ghi nhận |
|---|---|
| SSH vào Decoy | Phiên `1a26004a4320` từ `192.168.255.130:52947` lúc 15:16:54. Gateway ghi đích `127.0.0.1:2225` và Cowrie ghi đăng nhập thành công. |
| Phân tích hành vi | Chu kỳ `77900501` của phiên `a24dce67ff04` gắn nhãn `cloud_discovery` bằng LLM trong 18,74 giây. Điểm rủi ro 40, tuyến dự kiến Cowrie và thực thi **Chỉ quan sát**. |
| Agent ghim IP và Gateway chuyển tuyến | IP `192.168.255.130` vào Decoy lúc 19:10:47. Agent ghim phiên `fd5c3bb3b780` lúc 19:11:28 với điểm 100. Kết nối mới từ cổng nguồn `49079` vào Cowrie `2226` lúc 19:23:19 và đăng nhập thành công. |
| Tuyến Normal | IP tin cậy `192.168.255.50` có một kết nối TCP đang mở trên tuyến `2224`. |
| Cập nhật tệp mồi | Tool API cập nhật `db_config.txt` lúc 21:45:36 ngày 11/12/2026. Bản ghi trước/sau cho thấy mật khẩu mồi đổi. |

Ảnh 01–07 ghi nhận ngày 04/12/2026, ảnh 08 ghi nhận ngày 11/12/2026, theo giờ Việt Nam. **Ảnh 02, ảnh 03 và ảnh 08 thuộc các lượt riêng.** Ảnh **04–06** nối bằng chứng của cùng một chuỗi chuyển tuyến, từ lúc ghim IP đến lúc phiên mới đăng nhập vào Cowrie.

## Giới hạn của kịch bản đã chạy

- Lượt thử tải qua mạng chỉ xác nhận **yêu cầu tải**. Với các lần HTTP báo lỗi hoặc không có bản ghi chuyển tệp thành công, đánh dấu kết quả là chưa xác minh.
- Marker được ghi vào tệp chỉ chứng minh có sự kiện ghi tệp. Cần bằng chứng riêng nếu muốn trình bày rằng một chương trình đã chạy.
- Tên tệp trong đường dẫn hoặc tham số URL chỉ cho thấy tên xuất hiện trong yêu cầu. Kết luận về dữ liệu gửi ra cần bằng chứng có nội dung được truyền.
- Bước mô phỏng đăng nhập sai phải ghi rõ là mô phỏng nếu thiếu bản ghi xác thực tương ứng. Chỉ dùng phiên SSH đã đối chiếu với log máy chủ làm hình minh chứng phiên thật.

## Thứ tự quay

1. **Mở đầu.** Mở Tổng quan và Điều phối IP. Cho thấy các dịch vụ sẵn sàng, ba tuyến và trạng thái IP trước lượt quay.
2. **Phiên SSH đầu tiên.** Dùng tài khoản demo được cấp phép và mở phiên SSH qua Gateway. Cho thấy lệnh kiểm tra vô hại như `whoami` hoặc `hostname`. Trong Gateway, giữ IP, giờ, mã kết nối và tuyến Decoy trong cùng khung hình.
3. **Phân tích và ghim.** Khi Agent ghi chu kỳ của lượt demo, chụp mã phiên, nguồn phân loại, điểm rủi ro và tuyến đề xuất. Trong Điều phối IP, chọn IP nguồn để chụp bảng bằng chứng gồm mã kết nối Decoy, chu kỳ cùng phiên, giờ ghim và kết nối mới vào Cowrie. Nếu chưa có chu kỳ phù hợp, giữ nguyên trạng thái thiếu bằng chứng khi quay.
4. **Phiên SSH tiếp theo.** Mở một kết nối mới từ cùng IP. Quay bản ghi Gateway vào Cowrie và bản ghi Cowrie của phiên mới, gồm đăng nhập thành công nếu xuất hiện trong log. Nếu chưa thấy mốc này, giữ trạng thái trên màn hình và ghi rõ phần còn thiếu.
5. **Kết luận.** Đối chiếu hai mã kết nối Gateway, mã phiên kích hoạt, giờ ghim và kết quả thực thi. Nếu lượt đó chỉ quan sát, hiển thị rõ trạng thái `no_action`.

**Ảnh bổ sung nếu cần** gồm phiên Normal của IP tin cậy và kết quả một hành động thích ứng đã thực thi. Mỗi ảnh bổ sung cần có log tương ứng của lượt đó.

## Ảnh minh chứng

Các ảnh nằm trong [thư mục ảnh demo](docs/demo/README.md). Thông tin xác thực trong các ảnh Cowrie và ảnh trước/sau là dữ liệu mồi của lab.

### 01 · Tổng quan trước lượt quay

Tool API, Agent và Gateway sẵn sàng. Dashboard hiển thị cả ba tuyến và cho thấy IP `192.168.255.130` chưa được bật chuyển hướng sang Cowrie ở thời điểm chụp.

![Tổng quan trước lượt quay](docs/demo/01-overview.webp)

### 02 · SSH thật và vào Decoy

Gateway ghi kết nối từ `192.168.255.130:52947` vào SSH Decoy `2225` lúc **15:16:54**. Bản ghi Cowrie cùng IP, cổng nguồn và thời điểm có sự kiện `cowrie.login.success` thuộc phiên `1a26004a4320`.

![Gateway ghi kết nối vào SSH Decoy](docs/demo/02-ssh-decoy.webp)

![Cowrie xác nhận đăng nhập của phiên Decoy](docs/demo/02-ssh-decoy-login.webp)

### 03 · Chu kỳ phân tích của phiên

Phiên `a24dce67ff04`, chu kỳ `77900501`, có một mục được LLM gắn nhãn `cloud_discovery`. Lượt này mất **18,74 giây**, có **40 điểm rủi ro** và ghi nhận **Chỉ quan sát** ở phần thực thi.

![Chu kỳ phân tích và kết quả của Agent](docs/demo/03-agent-cycle.webp)

### 04 · Mốc ghim IP

Trang Điều phối IP đối chiếu kết nối vào Decoy lúc **19:10:47** với phiên kích hoạt `fd5c3bb3b780`. Agent ghim IP lúc **19:11:28** với **100 điểm rủi ro**. Tại thời điểm chụp, bảng còn chờ kết nối mới vào Cowrie.

![Thời điểm và phiên kích hoạt ghim IP](docs/demo/04-pin-evidence.webp)

### 05 · Kết nối mới vào Cowrie

Gateway ghi kết nối mới từ `192.168.255.130:49079` lúc **19:23:19**, đích **`127.0.0.1:2226`**, trạng thái TCP **Đang kết nối**. Cùng bảng còn có kết nối Decoy trước lúc ghim, với cổng nguồn `52729`.

![Lịch sử Gateway xác nhận kết nối mới vào Cowrie](docs/demo/05-gateway-cowrie.webp)

### 06 · Phiên SSH mới trong Cowrie

Nhật ký Cowrie ghi `cowrie.session.connect` và `cowrie.login.success` lúc **19:23:19**. IP và cổng nguồn `192.168.255.130:49079` khớp với kết nối mới trong ảnh 05.

![Cowrie ghi nhận kết nối và xác thực SSH thành công](docs/demo/06-cowrie-session.webp)

### 07 · Tuyến Normal của IP tin cậy

Thẻ **Normal · 2224** cho thấy một kết nối TCP đang mở từ IP tin cậy `192.168.255.50`, với lần kết nối gần nhất lúc **19:28:00**.

![IP tin cậy đi vào tuyến Normal](docs/demo/07-normal-optional.webp)

### 08 · Cập nhật tệp mồi

Ảnh mới ngày 11/12/2026. Phiên kích hoạt mở lúc **21:43:53**, Tool API cập nhật `db_config.txt` lúc **21:45:36**, phiên đóng lúc **21:47:16**. So sánh trước/sau cho thấy `DB_PASSWORD` của tệp mồi giả lập thay đổi, các trường cấu hình khác giữ nguyên. Bảng diễn biến bên dưới đối chiếu mốc cập nhật với thời gian phiên Cowrie.

![Nội dung db_config trước và sau khi Tool API cập nhật, cùng diễn biến phiên Cowrie](docs/demo/08-artifact-update.webp)

## Video demo

**Chỗ dành cho video sau khi quay.** Điền liên kết video và mốc thời gian cho phiên Decoy, phân tích Agent, ghim IP và phiên Cowrie mới.

<!-- [Xem video demo SSH thật](URL_VIDEO_DEMO) -->
<!-- Mốc video: 00:00 Mở đầu · MM:SS Decoy · MM:SS Agent · MM:SS Ghim IP · MM:SS Cowrie -->
