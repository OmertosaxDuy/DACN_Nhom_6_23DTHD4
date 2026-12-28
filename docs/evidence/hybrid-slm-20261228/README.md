# Minh chứng Hybrid SLM — 28/12/2026

Bộ 20 ảnh gốc do nhóm thu thập từ Dashboard và Terminal. Log Multi-IP gồm cả ngày 25/12; các nhóm ảnh khác nhau không mặc định thuộc cùng một phiên. Không chỉnh sửa nội dung ảnh. Các thông tin xác thực trong tệp mồi là dữ liệu lab; kiểm tra lại trước khi công bố.

## E01, E03 — Kết quả Agent và lịch sử Tool API

![Kết quả Hybrid Agent và Tool API](01-hybrid-agent.webp)

26 lệnh: Rule 13, SLM 13, Cache 0; phân tích 40,40 giây; risk 100, tuyến dự kiến Cowrie. Dashboard ghi nhận ba cập nhật đã thực thi, sự kiện 269–271. Tỷ lệ SLM 50% là mức tham gia phân loại, không phải accuracy.

## E02 — Chi tiết phân loại 26 lệnh

| Mục | Nguồn | Ảnh |
| --- | --- | --- |
| 01-03 | Rule | [Xem ảnh](02-command-analysis-01-03.webp) |
| 04-06 | Rule, SLM | [Xem ảnh](02-command-analysis-04-06.webp) |
| 07-09 | SLM | [Xem ảnh](02-command-analysis-07-09.webp) |
| 10-12 | SLM, Rule | [Xem ảnh](02-command-analysis-10-12.webp) |
| 13-15 | SLM | [Xem ảnh](02-command-analysis-13-15.webp) |
| 16-18 | SLM | [Xem ảnh](02-command-analysis-16-18.webp) |
| 19-21 | SLM, Rule | [Xem ảnh](02-command-analysis-19-21.webp) |
| 22-24 | Rule | [Xem ảnh](02-command-analysis-22-24.webp) |
| 25-26 | Rule | [Xem ảnh](02-command-analysis-25-26.webp) |

Các ảnh thể hiện đủ 26 mục, 13 Rule và 13 SLM; không thấy session/cycle ID trong các khung chụp. Chưa đối chiếu định danh với E01. Mục 09 chưa nhận diện thao tác ghi tệp qua chuyển hướng; không diễn giải các nhãn là hoàn toàn chính xác.

## E04 — Gateway, ghim IP và đăng nhập Cowrie

![Lịch sử Gateway ba tuyến](04-gateway-routing.webp)

![Mốc ghim IP](05-ip-pinning.webp)

Ngày 28/12: Decoy lúc 11:00:24; Agent phân tích và ghim IP 192.168.255.130 lúc 11:00:50, phiên `bfd46af04936`, risk 100. Gateway ghi nhận kết nối mới tới Cowrie lúc 13:32:52 và 13:43:42. Không phải chuyển phiên SSH đang mở.

![Sự kiện Cowrie](06-cowrie-session.webp)

Phiên `ed60bf1e7353`, cổng nguồn 48425, lúc 13:43:42, có `cowrie.session.connect` và `cowrie.login.success`, khớp lịch sử Gateway theo IP, thời gian và cổng nguồn.

## E05 — Cập nhật tệp mồi và trạng thái vật lý

![Backup credentials trước/sau](07-artifact-backup-before-after.webp)

![DB config trước/sau](07-artifact-db-before-after.webp)

![Cloud keys trước/sau](07-artifact-cloud-before-after.webp)

Deception timeline phiên `ed60bf1e7353` (Dashboard hiển thị một lệnh): ba cập nhật lúc 13:44:25, 13:44:26 và 13:44:28. Chưa đối chiếu với sự kiện 269–271 của E01.

![SHA-256 và thời điểm sửa đổi](10-artifact-sha256.webp)

Hash hiện tại và mtime vật lý; mtime khớp thời điểm cập nhật trong timeline đến từng giây. Không có hash trước cập nhật, không tuyên bố đã kiểm chứng thay đổi hash trước/sau.

## E06 — Multi-IP và nhật ký Agent

![Dashboard Multi-IP](08-multi-ip-dashboard.webp)

8 IP nguồn, 1.645 phiên telemetry tích lũy, 0 phiên chưa có thời điểm đóng, 3 IP có nhật ký phân tích trong 100 chu kỳ lưu gần nhất. Không phải số phiên do AI phân tích hay số kết nối TCP đang mở.

![Log Agent và ghim IP](09-agent-execution-log.webp)

![Log hoàn thành chu kỳ của hai IP](09-multi-ip-terminal.webp)

Log hoàn thành chu kỳ của Windows 192.168.255.1 ngày 25/12 và Kali 192.168.255.130 ngày 28/12. Hai nhóm log ở các lượt thử và tiến trình khác nhau; không chứng minh xử lý đồng thời hoặc hồi quy Multi-IP trên phiên bản Hybrid cuối.

## Kiểm tra tính toàn vẹn ảnh

[SHA256SUMS.txt](SHA256SUMS.txt) ghi hash của 20 ảnh trong gói, không phải hash các tệp mồi.

[Xem tài liệu demo](../../../DEMO.md#minh-chứng-phiên-bản-hiện-hành).
