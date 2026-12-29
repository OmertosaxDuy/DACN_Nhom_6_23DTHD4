### B11 – Kiểm thử khả năng theo dõi nhiều IP nguồn

> **Minh chứng lịch sử:** Các kết quả và ảnh bên dưới thuộc phiên bản thực nghiệm được ghi ngày/commit tương ứng, không phải phép kiểm thử hồi quy của Hybrid SLM ngày 28/12/2026. Xem [checklist minh chứng hiện hành](../DEMO.md#minh-chứng-phiên-bản-hiện-hành).

Ngày 25/12/2026, nhóm kiểm thử chế độ `DACN_AGENT_MULTI_IP=1` với Kali Linux (`192.168.255.130`) và Windows (`192.168.255.1`). Agent xử lý 4 phiên SSH và hoàn thành 7/7 chu kỳ, điểm rủi ro đều bằng 0, độ trễ từ 0,12 đến 39,00 giây; không thấy lỗi Multi-IP trong đoạn log kiểm thử.

![Nhật ký kiểm thử Multi-IP](results/multi_ip_20261225_terminal.webp)

*Minh chứng nhật ký: hai IP nguồn, bốn phiên SSH và bảy chu kỳ hoàn thành.*

![Dashboard hiển thị hai IP có nhật ký phân tích gần đây](results/multi_ip_20261225_dashboard.webp)

*Dashboard thống kê IP xuất hiện trong tối đa 100 chu kỳ lưu gần nhất, không phải số kết nối đang hoạt động.*

Phiên bản Agent: `4c6edfbd17a8a72973a94720d905d6d7afb8132b`; cập nhật Dashboard: `dec2cc3e58313635428ea2b74af4e45c290183e3`. Phép thử xác nhận xử lý nhiều IP tuần tự ở mức cơ bản, chưa đánh giá chịu tải, xử lý song song hay thích ứng đồng thời.
