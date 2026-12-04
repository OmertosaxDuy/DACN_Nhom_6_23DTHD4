# Workflow hệ thống và AI Agent

## Luồng phiên SSH

```mermaid
flowchart LR
    SSH["Kết nối SSH mới"] --> GW["Gateway 2223"]
    GW -->|"IP tin cậy"| N["Normal 2224"]
    GW -->|"IP chưa ghim"| D["Decoy 2225"]
    GW -->|"IP đã ghim"| H["Cowrie 2226"]
```

Gateway chọn tuyến khi mở kết nối. Sau khi IP được ghim, kết nối hiện tại vẫn ở backend ban đầu. Lần kết nối tiếp theo là thời điểm kiểm chứng tuyến mới.

```mermaid
flowchart LR
    S["Nhật ký phiên SSH"] --> P["Pipeline và Tool API"]
    P --> A["Quy tắc và Qwen"]
    A --> R["Điểm rủi ro và quyết định"]
    R --> U["Tổng quan và Điều phối IP"]
```

## Từ quan sát đến hành động

1. **Thu thập.** Cowrie ghi sự kiện mở phiên, xác thực và lệnh. Pipeline chuẩn hóa nhật ký rồi lưu vào SQLite. Agent đọc dữ liệu theo IP và mã phiên qua Tool API.
2. **Phân tích.** Quy tắc xử lý các mẫu rõ ràng như liệt kê tài khoản, đọc tệp mồi và yêu cầu tải. Qwen diễn giải những lệnh còn lại. Bảng nguồn phân loại giữ riêng Quy tắc, LLM, Cache và Chưa rõ.
3. **Đánh giá.** Chính sách chấm điểm và chọn tuyến dựa trên các tín hiệu quan sát được. Đề xuất về hành động được kiểm tra bằng kiểu dữ liệu, danh sách hành động cho phép và trạng thái phiên.
4. **Thực thi.** Agent có thể chỉ quan sát, tăng giám sát hoặc thực hiện một cập nhật tệp mồi được phép. Trạng thái thích ứng và dấu vân tay bằng chứng hỗ trợ tránh áp dụng lại cùng một cập nhật.
5. **Đối chiếu.** Nhật ký chu kỳ phục vụ Tổng quan. Điều phối IP kết hợp trạng thái ghim với lịch sử Gateway để hiển thị kết nối trước và sau mốc ghim.

## Kiểm tra trước khi quay

1. Trên Tester, kiểm tra hai dịch vụ và trạng thái lắng nghe của Gateway cùng các backend. Dùng cấu hình lab sẵn có cho SSH Normal và SSH Decoy. Với phiên bản mô phỏng khác, ghi rõ backend đã dùng.
2. Mở **Tổng quan** và **Điều phối IP** theo [README](README.md). Tổng quan hiển thị tiến độ do Realtime Agent ghi vào thư mục trạng thái cục bộ. Kiểm tra Tool API, Ollama, và khả năng truy cập nhật ký Gateway. Nếu mở phiên mà chưa thấy phân tích, chờ chu kỳ mới và kiểm tra IP, thời gian, mã phiên đang chọn.
3. Chuẩn bị một người dùng SSH đã được cấp phép trong lab. Dùng một phiên mới cho mỗi mốc kết nối và một định danh ngắn, vô hại nếu cần đối chiếu hình ảnh.
4. Chỉ công bố ảnh đã che thông tin bí mật, giá trị trong tệp mồi, địa chỉ có thể nhận diện và nội dung log không cần thiết. Dùng cùng ký hiệu IP trong các hình thuộc một lượt demo.

```bash
systemctl is-active cyber-gateway.service cyber-realtime-agent.service
ss -ltn '( sport = :2223 or sport = :2224 or sport = :2225 or sport = :2226 )'
```

## Đọc và đối chiếu bằng chứng

| Nguồn | Dùng để chứng minh | Trường cần xem |
|---|---|---|
| Gateway | Backend TCP của từng kết nối | Thời gian, IP, `connection_id`, tuyến, lý do, backend, `status=connected` |
| Cowrie hoặc bản ghi phiên của lab | SSH đăng nhập và tương tác | Mã phiên, IP, giờ mở phiên, kết quả xác thực và sự kiện lệnh |
| Chu kỳ Agent | Phân loại, độ trễ và quyết định | `cycle_id`, `session_id`, số nguồn phân loại, điểm rủi ro và tuyến |
| Điều phối IP hoặc Agent journal | Thời điểm và phiên kích hoạt việc ghim | IP, mã phiên kích hoạt, giờ ghim và một kết nối mới sau ghim |
| Kết quả hành động | Phản hồi đã thực thi hoặc chỉ quan sát | Hành động đề xuất và trạng thái thực thi |

`connection_id` của Gateway và `session_id` của Cowrie thuộc hai nguồn khác nhau. Đối chiếu theo IP và thời gian, thêm cổng nguồn hoặc dấu hiệu phiên khi cả hai nguồn có trường đó. Giữ nguyên mã phiên khi trích chu kỳ Agent.

```bash
sudo journalctl -u cyber-gateway.service -b --no-pager | grep -F '[ROUTE_EVENT]' | tail -n 30
sudo journalctl -u cyber-realtime-agent.service -b --no-pager | grep -F '[DEMO_PIN]' | tail -n 20
```

## Tiêu chí khi demo chuyển tuyến tự động

- Gateway xác nhận kết nối đầu vào Decoy.
- Có phiên thật và chu kỳ Agent tương ứng với cùng IP. Chọn chu kỳ tạo quyết định trong lượt quay.
- Có mốc ghim cùng phiên kích hoạt.
- Gateway ghi nhận một kết nối mới sau mốc ghim, vào Cowrie với `reason=agent_pin` và `status=connected`.
- Cowrie ghi nhận phiên SSH hoặc xác thực tương ứng với kết nối mới. Trạng thái TCP tại Gateway chỉ xác nhận socket đến backend.

Nếu thiếu mốc ghim, có thể trình bày hai kết nối Gateway như bằng chứng hệ thống đã định tuyến qua Decoy và Cowrie. Mốc đó cần được bổ sung để xác nhận chuỗi Agent tự ghim của chính lượt quay. Xem [các vị trí dành cho ảnh và video](DEMO.md).
