# Demo SSH thật và bằng chứng hệ thống

## Mục tiêu và tình trạng

Demo cho thấy Gateway xử lý các kết nối SSH trong lab và Agent phân tích hành vi từ phiên quan sát được. Khi quay, ưu tiên **hai kết nối SSH thật có mã khác nhau**, **mốc Agent ghim IP**, và **phiên Cowrie tương ứng**.

| Hạng mục | Bằng chứng đã có từ log | Mức xác nhận |
|---|---|---|
| Decoy → Cowrie | 10:09:04 vào Decoy `2225`. 10:11:37 vào Cowrie `2226` với `agent_pin`. Hai mã kết nối khác nhau. | Đã xác nhận ở Gateway |
| Phân tích hành vi | Chu kỳ 14:00:19 phân tích 26 lệnh trong 43,1 giây, gồm 22 Quy tắc và 4 LLM. Điểm rủi ro 100. | Đã xác nhận ở Agent |
| Agent tự ghim trong cùng lượt quay | Chu kỳ 14:00:19 đến sau một kết nối Cowrie lúc 13:59:31. Cần quay hoặc trích thêm mốc ghim của đúng phiên kích hoạt. | Còn thiếu một chuỗi bằng chứng cùng lượt |
| Thực thi hành động thích ứng | Chu kỳ trên ghi `observe_only` và `no_action`. | Đã xác nhận lượt đó chỉ quan sát |

Các mốc trên dùng giờ Việt Nam. Khi trích ảnh, giữ giờ và mã phiên nhất quán. Đừng ghép chu kỳ 14:00:19 làm nguyên nhân của kết nối 13:59:31.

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

## Vị trí chèn ảnh

Đặt ảnh dưới [`docs/demo/`](docs/demo/README.md) theo tên trong từng mục. Khi đã có ảnh, bỏ dấu chú thích HTML quanh dòng ảnh tương ứng. Không đưa mật khẩu, token hay nội dung tệp mồi vào ảnh.

### 01 · Tổng quan trước lượt quay

Cần thấy ba thẻ tuyến, trạng thái dịch vụ và bối cảnh lab.
<!-- ![Tổng quan trước lượt quay](docs/demo/01-overview.png) -->

### 02 · SSH thật và vào Decoy

Chụp terminal SSH với một dòng phản hồi vô hại. Chụp thêm dòng Gateway gồm thời gian, tuyến Decoy, backend, mã kết nối và trạng thái. Có thể ghép hai cửa sổ trong một ảnh.
<!-- ![Phiên SSH thật và Gateway chọn Decoy](docs/demo/02-ssh-decoy.png) -->

### 03 · Chu kỳ phân tích của phiên

Chụp mã phiên hoặc chu kỳ, số lệnh, số theo Quy tắc và LLM, độ trễ, điểm rủi ro và tuyến đề xuất. Có thể dùng một ảnh thứ hai nếu không vừa khung.
<!-- ![Chu kỳ Agent và quyết định tuyến](docs/demo/03-agent-cycle.png) -->

### 04 · Mốc ghim IP

Chụp Điều phối IP, giữ IP, mã phiên kích hoạt và giờ ghim trong cùng ảnh. Dòng `[DEMO_PIN]` của Agent journal là bằng chứng bổ sung.
<!-- ![Thời điểm và phiên kích hoạt ghim IP](docs/demo/04-pin-evidence.png) -->

### 05 · Kết nối mới vào Cowrie

Cần thấy dòng Gateway có Cowrie `2226`, `agent_pin`, `connected`, và mã kết nối khác ảnh 02.
<!-- ![Gateway xác nhận kết nối mới vào Cowrie](docs/demo/05-gateway-cowrie.png) -->

### 06 · Phiên SSH mới trong Cowrie

Chụp bản ghi mở phiên, xác thực thành công nếu có, và một tương tác vô hại. Giữ giờ và thông tin đối chiếu với ảnh 05 trong khung.
<!-- ![Cowrie ghi nhận phiên SSH thật](docs/demo/06-cowrie-session.png) -->

### 07 · Tuyến Normal của IP tin cậy, nếu trình bày

Chụp một phiên demo tương ứng và dòng Gateway có `allow_normal` tới `2224`.
<!-- ![IP tin cậy đi vào tuyến Normal](docs/demo/07-normal-optional.png) -->

## Video demo

**Chỗ dành cho video sau khi quay.** Điền liên kết video và mốc thời gian cho phiên Decoy, phân tích Agent, ghim IP và phiên Cowrie mới.

<!-- [Xem video demo SSH thật](URL_VIDEO_DEMO) -->
<!-- Mốc video: 00:00 Mở đầu · MM:SS Decoy · MM:SS Agent · MM:SS Ghim IP · MM:SS Cowrie -->
