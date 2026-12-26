# AI Agent hỗ trợ Cyber Deception thích ứng dựa trên Honeypot

**Đồ án chuyên ngành — HUTECH, nhóm 6 (23DTHD4)**

Lê Duy · Lê Phi Hoàng · Phạm Nhật Huy | GVHD: ThS. Đinh Phương Nam

## Tài liệu đồ án — Xem nhanh

> **Dành cho giảng viên và hội đồng:** Báo cáo, slide thuyết trình và video demo được tập trung ngay tại đây.

| Tài liệu | Nội dung | Truy cập |
| :--- | :--- | :--- |
| **📘 Báo cáo đồ án (Word)** | Kiến trúc, phương pháp, triển khai và thực nghiệm | [Xem file](./2380600334_L%C3%AA_Duy_Nh%C3%B3m_6.docx) · [Tải DOCX](https://raw.githubusercontent.com/OmertosaxDuy/DACN_Nhom_6_23DTHD4/main/2380600334_L%C3%AA_Duy_Nh%C3%B3m_6.docx) |
| **📊 Slide thuyết trình (PowerPoint)** | Tổng quan hệ thống, kết quả và slide dự phòng phản biện | [Xem file](./Slide_DACN_Nhom6.pptx) · [Tải PPTX](https://raw.githubusercontent.com/OmertosaxDuy/DACN_Nhom_6_23DTHD4/main/Slide_DACN_Nhom6.pptx) |
| **▶️ Video demo** | Minh họa hoạt động của hệ thống | [Xem trên YouTube](https://youtu.be/zk3xCTRDRx8) |
| **🖼️ Minh chứng thực nghiệm** | Ảnh Dashboard, nhật ký SSH và các kịch bản B1–B10 | [Xem minh chứng](DEMO.md#bộ-ảnh-minh-chứng-demo-ssh-thật) |
| **📋 Kiểm thử bổ sung Multi-IP** | Kết quả kiểm thử và ảnh minh chứng B11 | [Xem kết quả](experiments/MULTI_IP_EVIDENCE.md) |

**Tài liệu kỹ thuật:** [Kiến trúc](ARCHITECTURE.md) · [Quy trình](WORKFLOW.md) · [Tool API](TOOL_API.md) · [Báo cáo thực nghiệm](experiments/EXPERIMENT_REPORT.md)

---

## 1. Tổng quan

Hệ thống thu thập hành vi SSH từ môi trường mồi, phân tích bằng Rule-based kết hợp Qwen3 1.7B chạy cục bộ qua Ollama, và phản ứng có kiểm soát. Đóng góp là tích hợp cơ chế thích ứng và điều phối kết nối, không phải huấn luyện mô hình AI mới.

```mermaid
flowchart TD
    C[SSH client] --> G[Gateway 2223]
    G -->|IP tin cậy| N[Normal 2224]
    G -->|Chưa ghim| D[SSH Decoy 2225]
    G -->|Đã ghim| H[Cowrie 2226]
    D --> P[Data Pipeline]
    H --> P
    P --> S[SQLite]
    S --> A[Tool API]
    A --> R[Hybrid Agent]
    R --> V[Python Policy / Validator]
    V -->|Hành động hợp lệ| A
    V -->|Trạng thái ghim| G
```

Gateway chọn backend cho mỗi kết nối mới; không di chuyển phiên SSH đang mở. Với IP ngoài danh sách tin cậy, tuyến mặc định là Decoy nếu chưa ghim; lỗi đọc trạng thái ghim có thể dẫn tới Cowrie theo cơ chế fail-closed. Hai tuyến mồi dùng cùng image Cowrie nhưng cấu hình và log riêng. Cổng 2222 dành cho lab trực tiếp.

## 2. Vai trò AI và kiểm soát

- Python nhận diện hành vi theo quy tắc; Qwen hỗ trợ phân loại các lệnh chưa khớp và đề xuất phản ứng.
- Python tính điểm rủi ro theo heuristic, kiểm tra điều kiện ghim và kiểm soát đầu ra.
- Tool API chỉ thực hiện hành động được phép; nội dung tệp mồi tạo từ template Python.
- Ba hành động: `observe_only`, `increase_monitoring`, `update_artifact`.
- Tăng giám sát là thay đổi trạng thái chính sách, chưa chứng minh tăng tần suất log.
- Fingerprint bằng chứng hỗ trợ tránh cập nhật lặp theo phiên và tệp. Tăng giám sát không phải điều kiện bắt buộc để cập nhật tệp.

## 3. Kết quả thực nghiệm

| Nội dung | Kết quả và phạm vi |
|---|---|
| Demo chức năng B1–B10 | Minh chứng thuộc các phiên bản cũ; kiểm tra lại đầy đủ trên bản mới chưa hoàn thành |
| Hybrid | 22/26 lệnh qua rule, 4/26 qua Qwen; không phải độ chính xác |
| Static / Adaptive | 5 phiên mỗi nhóm; trung bình 2/3 lệnh, 0,756/1,022 giây; 0/5 và 5/5 lượt đọc manifest |
| Multi-IP (25/12/2026) | Kali 192.168.255.130 và Windows 192.168.255.1; 4 phiên, 7/7 chu kỳ hoàn thành, 0,12–39,00 giây; điểm rủi ro đều 0 |
| Dashboard | Hiển thị hai IP trong tối đa 100 chu kỳ lưu gần nhất; giữ giao diện demo cũ |

Static/Adaptive chỉ đánh giá máy khách mô phỏng, chưa tách được tác động của AI khỏi nội dung chỉ dẫn. Multi-IP xử lý tuần tự, chưa kiểm thử chịu tải hoặc thực thi thích ứng đồng thời.

[Xem ảnh minh chứng Multi-IP (Terminal và Dashboard)](experiments/MULTI_IP_EVIDENCE.md) · [Báo cáo thực nghiệm chi tiết](experiments/EXPERIMENT_REPORT.md)

## 4. Phiên bản và minh chứng

| Mốc | Commit |
|---|---|
| Demo cũ | [13ec191](https://github.com/OmertosaxDuy/DACN_Nhom_6_23DTHD4/commit/13ec19161a088a076c81a82bdbafe02a11fcbccf) |
| Static / Adaptive | [3ddd386](https://github.com/OmertosaxDuy/DACN_Nhom_6_23DTHD4/commit/3ddd3861400b61132b5de5ef9477a60e5aafdb76) |
| Bàn giao SSH | [b974c7e](https://github.com/OmertosaxDuy/DACN_Nhom_6_23DTHD4/commit/b974c7e684f8f4ac6ecbe693eee894da78c76723) |
| Multi-IP | [4c6edfb](https://github.com/OmertosaxDuy/DACN_Nhom_6_23DTHD4/commit/4c6edfbd17a8a72973a94720d905d6d7afb8132b) |
| Dashboard | [dec2cc3](https://github.com/OmertosaxDuy/DACN_Nhom_6_23DTHD4/commit/dec2cc3e58313635428ea2b74af4e45c290183e3) |

Nhánh mặc định `main` là bản xem tổng hợp; [commit bàn giao b974c7e](https://github.com/OmertosaxDuy/DACN_Nhom_6_23DTHD4/commit/b974c7e684f8f4ac6ecbe693eee894da78c76723) lưu bản trước nâng cấp. Lịch sử các nhánh phát triển được bảo toàn qua commit hợp nhất. Video demo cũ minh họa chức năng ở phiên bản tương ứng, không phải minh chứng hồi quy bản Multi-IP.

## 5. Xem mã nguồn và vận hành

| Thành phần | Đường dẫn |
|---|---|
| Gateway | [gateway/](gateway/) |
| Agent | [agent/](agent/) |
| Tool API | [tool_api/](tool_api/) |
| Thu thập dữ liệu | [data_pipeline/](data_pipeline/) |
| Dashboard | [demo_ui.py](demo_ui.py), [routing_demo_ui.py](routing_demo_ui.py) |
| Cấu hình | [.env.example](.env.example), [docker-compose.yml](docker-compose.yml) |
| Dữ liệu đo | [static_vs_adaptive.csv](experiments/results/static_vs_adaptive.csv) |

Môi trường demo VMware: Ubuntu 192.168.255.128, Kali 192.168.255.130, Windows/Ollama 192.168.255.1. Tool API chạy local cổng 8000, Dashboard cổng 8501 và trang điều phối cổng 8502 trong lab. Chế độ Multi-IP bật bằng `DACN_AGENT_MULTI_IP=1` trong cấu hình Agent; mặc định giữ chế độ một IP. Không đưa API key hoặc mật khẩu lab lên repository.

## 6. Tài liệu chi tiết

- [Kịch bản B1–B10 (tài liệu lịch sử)](https://github.com/OmertosaxDuy/DACN_Nhom_6_23DTHD4/blob/f6a881f0b87e5d8ff33df56c85ec99d621ec61b2/WORKFLOW.md#44-demo-b1-b10)
- [Đợt đánh giá mô hình, độ trễ và khảo sát (commit lịch sử)](https://github.com/OmertosaxDuy/DACN_Nhom_6_23DTHD4/blob/a39aa9cea90a636ecbeff7282096e694c6f7cf4f/experiments/EXPERIMENT_REPORT.md) · [PR #3](https://github.com/OmertosaxDuy/DACN_Nhom_6_23DTHD4/pull/3)


- [ARCHITECTURE.md](ARCHITECTURE.md), [WORKFLOW.md](WORKFLOW.md), [TOOL_API.md](TOOL_API.md)
- [DEMO.md](DEMO.md), [Báo cáo Static vs Adaptive](experiments/EXPERIMENT_REPORT.md)

Các tài liệu chi tiết được giữ lại để đối chiếu lịch sử; một số mô tả prototype cũ chưa phản ánh đủ Gateway ba tuyến và xử lý phiên đang mở. Khi có khác biệt, dùng mã nguồn tại commit tương ứng và phạm vi thực nghiệm nêu trên.

## 7. Giới hạn

Chưa đánh giá độ chính xác bằng tập nhãn chuẩn, khả năng chịu tải, phân tích song song hoặc chống nhận diện Honeypot ở quy mô thực tế. SSH Host Key có thể khác nhau giữa backend; IP pinning và tệp mồi dùng chung có thể ảnh hưởng các phiên khác. Chưa kiểm thử hồi quy đầy đủ sau nâng cấp Multi-IP.
