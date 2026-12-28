# Minh chứng Hybrid SLM — 28/12/2026

Thư mục dành cho ảnh minh chứng phiên bản Hybrid SLM. Nhóm đã thu thập ảnh cục bộ; ảnh nhị phân chưa được tải vào thư mục tại thời điểm tạo chỉ mục này.

| Nhóm | Tên ảnh dự kiến | Phạm vi xác nhận |
| --- | --- | --- |
| E01, E03 | `01-hybrid-agent.webp` | Dashboard: risk 100, tuyến Cowrie dự kiến, 13 Rule / 13 SLM / 0 Cache, 40,40 giây; Tool API báo success, sự kiện 269–271. |
| E02 | `02-command-analysis-*.webp` (9 ảnh) | Danh sách 26 lệnh, nguồn phân loại và nhãn; cần đối chiếu session/cycle với E01. Không phải đánh giá độ chính xác. |
| E04 | `04-gateway-routing.webp` | Lịch sử TCP của ba tuyến Decoy, Normal, Cowrie; chưa xác nhận phiên Agent kích hoạt ghim hoặc đăng nhập backend. |
| E05 | `07-artifact-*-before-after.webp` (3 ảnh) | Nội dung trước/sau được lưu trong Deception timeline của phiên ed60bf1e7353, ngày 28/12, 13:44:25–13:44:28. Phiên này hiển thị một lệnh, chưa đối chiếu với phiên E01. Không thay thế kiểm tra hash tệp vật lý độc lập. |

Cần bổ sung mốc ghim IP, session kích hoạt và log backend tương ứng. Chỉ công bố giá trị mật khẩu/khóa giả lập của tệp mồi; không đưa thông tin xác thực thật lên GitHub.

[Xem checklist tổng thể](../../../DEMO.md#minh-chứng-phiên-bản-hiện-hành).
