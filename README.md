# AI Agent hỗ trợ Cyber Deception thích ứng dựa trên Honeypot

**Đồ án chuyên ngành — HUTECH, nhóm 6 (23DTHD4)**

Lê Duy · Lê Phi Hoàng · Phạm Nhật Huy | GVHD: ThS. Đinh Phương Nam

## Tài liệu đồ án — Xem nhanh

> **Dành cho giảng viên và hội đồng:** Báo cáo, slide thuyết trình và video demo được tập trung ngay tại đây.

| Tài liệu | Nội dung | Truy cập |
| :--- | :--- | :--- |
| **📘 Báo cáo đồ án (Word, bản lịch sử)** | Chưa đồng bộ Hybrid 28/12 | [Xem file](./2380600334_L%C3%AA_Duy_Nh%C3%B3m_6.docx) · [Tải DOCX](https://raw.githubusercontent.com/OmertosaxDuy/DACN_Nhom_6_23DTHD4/main/2380600334_L%C3%AA_Duy_Nh%C3%B3m_6.docx) |
| **📊 Slide thuyết trình (PowerPoint, bản lịch sử)** | Chưa đồng bộ Hybrid 28/12 | [Xem file](./Slide_DACN_Nhom6.pptx) · [Tải PPTX](https://raw.githubusercontent.com/OmertosaxDuy/DACN_Nhom_6_23DTHD4/main/Slide_DACN_Nhom6.pptx) |
| **🖼️ Minh chứng phiên bản hiện hành** | Hybrid SLM 28/12; 20 ảnh Dashboard và Terminal theo 5 nhóm | [Xem bộ ảnh](docs/evidence/hybrid-slm-20261228/README.md) |
| **📋 Kiểm thử Multi-IP (lịch sử 25/12)** | Kết quả kiểm thử và ảnh minh chứng B11 | [Xem kết quả](experiments/MULTI_IP_EVIDENCE.md) |

**Lưu ý phiên bản (28/12/2026):** Bản Hybrid SLM mới ưu tiên phân loại trực tiếp bằng Qwen3:1.7b đối với nhóm lệnh kiểm kê thông thường đủ điều kiện. Phiên demo trên VMware ghi nhận 13/26 lệnh do SLM phân loại (50%), vượt mục tiêu 40%. Word, PowerPoint, video và minh chứng lịch sử chưa được cập nhật đồng bộ. Xem [PR #6](https://github.com/OmertosaxDuy/DACN_Nhom_6_23DTHD4/pull/6).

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
    A -->|Xác minh kết quả Tool API| F[ReAct feedback]
    F -->|Bằng chứng và hành động còn hợp lệ| R
```

Gateway chọn backend cho mỗi kết nối mới; không di chuyển phiên SSH đang mở. Với IP ngoài danh sách tin cậy, tuyến mặc định là Decoy nếu chưa ghim; lỗi đọc trạng thái ghim có thể dẫn tới Cowrie theo cơ chế fail-closed. Hai tuyến mồi dùng cùng image Cowrie nhưng cấu hình và log riêng. Cổng 2222 dành cho lab trực tiếp.

## 2. Vai trò AI và kiểm soát

- Hybrid classifier: Qwen3:1.7b trực tiếp phân loại nhóm lệnh kiểm kê thông thường đủ điều kiện theo các nhóm tối đa 4 lệnh, kèm cửa sổ lệnh liên quan trong cùng phiên; kết quả hợp lệ được sử dụng trong phân tích chính, không chỉ để chú thích.
- Rule giữ các bằng chứng nhạy cảm xác định được, kiểm tra giới hạn nhãn/độ tin cậy và làm dự phòng khi SLM lỗi hoặc trả kết quả không hợp lệ. Không ép đủ tỷ lệ bằng sửa bộ đếm. Phân loại theo ngữ cảnh không dùng lại cache theo từng lệnh; các luồng phân loại cũ vẫn có cache.
- Qwen chạy qua Ollama trên Windows, tắt Thinking và giữ model trong bộ nhớ 30 phút; yêu cầu phân tích ngữ cảnh 4096 token. Dashboard giữ bốn ô Rule, SLM, Cache, thời gian phân tích; tỷ lệ phân loại chính lưu trong telemetry.
- Python tính điểm rủi ro theo heuristic, kiểm tra điều kiện ghim và kiểm soát đầu ra.
- Tool API chỉ thực hiện hành động được phép; nội dung tệp mồi tạo từ template Python.
- Ba hành động: `observe_only`, `increase_monitoring`, `update_artifact`.
- Tăng giám sát là thay đổi trạng thái chính sách, chưa chứng minh tăng tần suất log.
- Fingerprint bằng chứng hỗ trợ tránh cập nhật lặp theo phiên và tệp. Tăng giám sát không phải điều kiện bắt buộc để cập nhật tệp.

### Vòng phản hồi ReAct V3

Agent quan sát telemetry, phân loại hành vi, xác định phạm vi hành động hợp lệ và yêu cầu Qwen chọn một hành động. Python kiểm tra đề xuất, thực thi qua Tool API, đọc lại trạng thái/lịch sử để xác nhận rồi đưa phản hồi vào lần chọn tiếp theo. Vòng lặp dừng khi không còn hành động hợp lệ, mô hình chọn quan sát, kết quả không xác nhận được, hoặc đạt giới hạn bước/thời gian. Không thực thi lệnh SSH quan sát được trên máy chủ. Mặc định ReAct tắt; cấu hình demo bật V3, tối đa 3 bước, ngân sách mềm 90 giây giữa các bước (không phải timeout cứng của mô hình).

## 3. Kết quả thực nghiệm

| Nội dung | Kết quả và phạm vi |
|---|---|
| Demo chức năng B1–B10 | Minh chứng thuộc các phiên bản cũ; kiểm tra lại đầy đủ trên bản mới chưa hoàn thành |
| Hybrid SLM hiện hành (28/12) | Dashboard: Rule 13, SLM 13, Cache 0 trên 26 lệnh; SLM 50%; phân tích 40,40 giây; risk 100, tuyến dự kiến Cowrie, 3 cập nhật tệp mồi báo đã thực thi (event 269–271) |
| Static / Adaptive | 5 phiên mỗi nhóm; trung bình 2/3 lệnh, 0,756/1,022 giây; 0/5 và 5/5 lượt đọc manifest |
| Multi-IP (25/12/2026) | Kali 192.168.255.130 và Windows 192.168.255.1; 4 phiên, 7/7 chu kỳ hoàn thành, 0,12–39,00 giây; điểm rủi ro đều 0 |
| Hồi quy sau merge (27/12) | 65/65 unit test đã chọn, 0,264 giây; không phải độ chính xác AI |
| ReAct V3 live (worktree) | 3/3 artifact cập nhật, lịch sử API và SHA-256 trước/sau xác nhận thay đổi vật lý |
| Multi-IP ReAct V3 (27/12) | 2 IP, 10 session, 12 chu kỳ hoàn thành cùng PID; hai phiên đầu có cập nhật artifact xác nhận qua API |
| Duy trì tiến trình | 05:55:28–07:13:31, 78 phút 03 giây, PID 674003, 0 restart, không thấy traceback/exception/error/timeout trong log đã lọc; tải tập trung đầu bài thử |
| Smoke test trên main | Session c3442415f0c5, risk 100, 11,05 giây, 3 cập nhật có content_changed=true (event 251–253) |
| Dashboard | Hai trang giám sát và điều phối IP trên cổng 8501; quan sát telemetry nhiều IP; quản trị ghim yêu cầu token |

Tỷ lệ SLM = số dòng phân loại cuối cùng từ SLM không qua cache / tổng số dòng phân loại. Mục tiêu ≥40% đạt trong phiên mới quan sát được, chưa chứng minh độ chính xác, khả năng hiểu toàn bộ ngữ cảnh hoặc tỷ lệ duy trì trên mọi phiên. Thời gian 40,40 giây là phép quan sát trên một phiên, không phải benchmark độ trễ có kiểm soát. Tuyến dự kiến không tự chứng minh Gateway đã chuyển kết nối mới; trạng thái thực thi trên Dashboard không thay thế kiểm tra SHA-256 vật lý cho phiên mới. [Bộ 20 ảnh minh chứng đã đính kèm repo](docs/evidence/hybrid-slm-20261228/README.md); log gốc chưa được đính kèm đầy đủ.

Static/Adaptive chỉ đánh giá máy khách mô phỏng, chưa tách được tác động của AI khỏi nội dung chỉ dẫn. Multi-IP xử lý tuần tự, chưa kiểm thử chịu tải hoặc thực thi thích ứng đồng thời.

[Xem ảnh minh chứng lịch sử Multi-IP (Terminal và Dashboard)](experiments/MULTI_IP_EVIDENCE.md) · [Báo cáo thực nghiệm chi tiết](experiments/EXPERIMENT_REPORT.md)

### Đánh giá AI có kiểm soát (nhánh riêng, phiên bản thực nghiệm lịch sử)

[Nhánh feature/ai-evaluation](https://github.com/OmertosaxDuy/DACN_Nhom_6_23DTHD4/tree/feature/ai-evaluation) giữ mã đánh giá, không nằm trong runtime main. ReAct V3 đạt 36/36 lượt trên bộ phát triển (12 kịch bản × 3), 36/36 lượt trên bộ challenge tổng hợp; đối chứng Rule-only đạt 12/12 trên challenge. Tool được mô phỏng; kết quả không chứng minh AI vượt Rule-only. Bộ phân loại pilot 24 lệnh tổng hợp do nhóm gán nhãn, thuộc phiên bản classifier trước tinh chỉnh cuối: exact match Rule/LLM/Hybrid lần lượt 41,67%/54,17%/62,50%; micro-F1 0,500/0,512/0,571. Chưa có tập nhãn độc lập đại diện thực tế.

## 4. Phiên bản và minh chứng

| Mốc | Commit |
|---|---|
| Demo cũ | [13ec191](https://github.com/OmertosaxDuy/DACN_Nhom_6_23DTHD4/commit/13ec19161a088a076c81a82bdbafe02a11fcbccf) |
| Static / Adaptive | [3ddd386](https://github.com/OmertosaxDuy/DACN_Nhom_6_23DTHD4/commit/3ddd3861400b61132b5de5ef9477a60e5aafdb76) |
| Bàn giao SSH | [b974c7e](https://github.com/OmertosaxDuy/DACN_Nhom_6_23DTHD4/commit/b974c7e684f8f4ac6ecbe693eee894da78c76723) |
| Multi-IP | [4c6edfb](https://github.com/OmertosaxDuy/DACN_Nhom_6_23DTHD4/commit/4c6edfbd17a8a72973a94720d905d6d7afb8132b) |
| ReAct V3 đã triển khai | [c902bad](https://github.com/OmertosaxDuy/DACN_Nhom_6_23DTHD4/commit/c902badd9bcc846fe2b6871c63bcc7c945c61d2f) · [PR #4](https://github.com/OmertosaxDuy/DACN_Nhom_6_23DTHD4/pull/4) |
| Hybrid SLM trực tiếp | [f085161](https://github.com/OmertosaxDuy/DACN_Nhom_6_23DTHD4/commit/f0851619d009e7c10338115af0c5258e834a916b) · [PR #6](https://github.com/OmertosaxDuy/DACN_Nhom_6_23DTHD4/pull/6) |
| Dashboard gọn | [a2a7e8e](https://github.com/OmertosaxDuy/DACN_Nhom_6_23DTHD4/commit/a2a7e8e5a5da63b072d5a29ae1bb127bd3ba72c8) |
| Dashboard cũ | [dec2cc3](https://github.com/OmertosaxDuy/DACN_Nhom_6_23DTHD4/commit/dec2cc3e58313635428ea2b74af4e45c290183e3) |

Bản Hybrid hiện tại kế thừa phiên bản ReAct; lịch sử cập nhật được lưu tại PR #6; [commit bàn giao b974c7e](https://github.com/OmertosaxDuy/DACN_Nhom_6_23DTHD4/commit/b974c7e684f8f4ac6ecbe693eee894da78c76723) lưu bản trước nâng cấp. Lịch sử các nhánh phát triển được bảo toàn qua commit hợp nhất. Video demo cũ minh họa chức năng ở phiên bản tương ứng, không phải minh chứng hồi quy bản Multi-IP.

## 5. Xem mã nguồn và vận hành

| Thành phần | Đường dẫn |
|---|---|
| Gateway | [gateway/](gateway/) |
| Agent | [agent/](agent/) |
| Tool API | [tool_api/](tool_api/) |
| Thu thập dữ liệu | [data_pipeline/](data_pipeline/) |
| Dashboard | [dashboard_app.py](dashboard_app.py), [demo_ui.py](demo_ui.py), [routing_demo_ui.py](routing_demo_ui.py) |
| Cấu hình | [.env.example](.env.example), [docker-compose.yml](docker-compose.yml) |
| Dữ liệu đo | [static_vs_adaptive.csv](experiments/results/static_vs_adaptive.csv) |

Môi trường demo VMware: Ubuntu 192.168.255.128, Kali 192.168.255.130, Windows/Ollama 192.168.255.1. Tool API chạy local cổng 8000; Dashboard hợp nhất cổng 8501 mặc định; phiên demo 28/12 sử dụng 8502 trên loopback. Không đưa API key, token quản trị hoặc mật khẩu lab lên repository.

### Chạy phiên bản đã triển khai trên môi trường lab hiện có

Sao lưu `.env`, database và trạng thái runtime trước khi nâng cấp. Giữ nguyên Docker volumes; không chạy hai Agent ghi dữ liệu cùng lúc. Dùng môi trường Python của dự án và Tool API/Ollama đã cấu hình theo [WORKFLOW.md](WORKFLOW.md). Thiết lập các biến sau trong `.env` (không ghi đè các secret hiện có):

```dotenv
OLLAMA_HOST=http://192.168.255.1:11434
OLLAMA_MODEL=qwen3:1.7b
DACN_AGENT_MULTI_IP=1
DACN_REACT_ENABLED=1
DACN_REACT_PROMPT_VERSION=v3
DACN_REACT_MAX_STEPS=3
DACN_REACT_BUDGET_SECONDS=90
EXECUTE_ACTIONS=true
```

Kiểm thử hồi quy offline:

```bash
PYTHONPATH=. python -m unittest agent.test_session_context agent.test_literal_analysis agent.test_campaign_performance agent.test_react_agent agent.test_react_prompt agent.test_model_response dashboard.test_dashboard -v
```

Nếu service đã được cài đặt, khởi động lại Agent sau khi cập nhật cấu hình:

```bash
sudo systemctl restart cyber-realtime-agent.service
systemctl status cyber-realtime-agent.service --no-pager
```

Hoặc chạy trực tiếp `python -u -m agent.realtime_agent` khi service chính đã dừng. Để mở Dashboard, dùng terminal riêng và đặt token quản trị ngẫu nhiên cục bộ:

```bash
source .venv-dashboard/bin/activate
export DACN_PIN_ADMIN_TOKEN="$(python3 -c 'import secrets; print(secrets.token_urlsafe(24))')"
python -m streamlit run dashboard_app.py --server.address 127.0.0.1 --server.port 8501
```

Truy cập `http://127.0.0.1:8501`, nhập Tool API key ở trang giám sát và token quản trị ở trang điều phối (xem token trong terminal riêng bằng `echo "$DACN_PIN_ADMIN_TOKEN"`; không chia sẻ). Token chỉ tồn tại trong môi trường terminal hiện tại. Chỉ thử nghiệm trên lab được phép. Hướng dẫn bổ sung: [ReAct V3](docs/REACT_V3_INTEGRATION.md), [Dashboard](docs/UNIFIED_DASHBOARD.md), [Literal analysis](docs/LITERAL_ANALYSIS_REFINEMENT.md).

### Demo 2 phút

- 0–20 giây: giới thiệu Gateway, các tuyến và Dashboard.
- 20–40 giây: tạo phiên SSH được phép trong lab và kết thúc phiên.
- 40–100 giây: theo dõi Agent phân tích, nguồn Rule/SLM, điểm rủi ro, đề xuất và bằng chứng thực thi.
- 100–120 giây: trình bày kết quả thích ứng và giới hạn. Chuẩn bị kết quả phiên đã chạy trước; nếu phiên mới chưa hoàn thành, nói rõ đang trình bày minh chứng lưu trước, không giả lập kết quả trực tiếp.

## 6. Tài liệu chi tiết

- [Kịch bản B1–B10 (tài liệu lịch sử)](https://github.com/OmertosaxDuy/DACN_Nhom_6_23DTHD4/blob/f6a881f0b87e5d8ff33df56c85ec99d621ec61b2/WORKFLOW.md#44-demo-b1-b10)
- [Đợt đánh giá mô hình, độ trễ và khảo sát (commit lịch sử)](https://github.com/OmertosaxDuy/DACN_Nhom_6_23DTHD4/blob/a39aa9cea90a636ecbeff7282096e694c6f7cf4f/experiments/EXPERIMENT_REPORT.md) · [PR #3](https://github.com/OmertosaxDuy/DACN_Nhom_6_23DTHD4/pull/3)


- [ARCHITECTURE.md](ARCHITECTURE.md), [WORKFLOW.md](WORKFLOW.md), [TOOL_API.md](TOOL_API.md)
- [DEMO.md](DEMO.md), [Báo cáo Static vs Adaptive](experiments/EXPERIMENT_REPORT.md)

Các tài liệu chi tiết được giữ lại để đối chiếu lịch sử; một số mô tả prototype cũ chưa phản ánh đủ Gateway ba tuyến và xử lý phiên đang mở. Khi có khác biệt, dùng mã nguồn tại commit tương ứng và phạm vi thực nghiệm nêu trên.

### Khảo sát nhận diện Honeypot và độ trễ SSH (lịch sử)

- Khảo sát thăm dò 2 thành viên đã biết đề tài, 4 lượt đánh giá: ở cả Static và Adaptive, 1/2 xác nhận nhận ra Honeypot, 1/2 chưa chắc chắn, 0/2 xác nhận không nhận ra. Chưa chứng minh Adaptive giảm nhận diện bẫy.
- Độ trễ trung vị trên Cowrie trực tiếp (5 mẫu/chỉ tiêu/chế độ): banner SSH 4,06 ms (Static) và 5,30 ms (Agent hoạt động); phản hồi lệnh 17,53 ms và 15,12 ms. Không qua Gateway; chưa đủ cơ sở quy chênh lệch cho Agent.

[Xem số đo, phương pháp và giới hạn trong báo cáo thực nghiệm](experiments/EXPERIMENT_REPORT.md#phụ-lục-thực-nghiệm-lịch-sử-độ-trễ-ssh-và-khảo-sát-nhận-diện-honeypot). Hai đợt đánh giá ngày 10/12/2026 là minh chứng lịch sử, không phải hồi quy Hybrid SLM cuối.

## 7. Giới hạn

Chưa đánh giá độ chính xác bằng tập nhãn chuẩn độc lập, khả năng chịu tải, phân tích song song hoặc chống nhận diện Honeypot ở quy mô thực tế. Bài thử 78 phút không phải tải liên tục, không chứng minh không rò rỉ bộ nhớ hay ổn định dài hạn. ReAct có ngân sách mềm, tệp mồi dùng chung, xác nhận lịch sử không chứng minh nội dung mới đã được đọc trong cùng phiên SSH. SSH Host Key có thể khác nhau giữa backend; IP pinning và tệp mồi dùng chung có thể ảnh hưởng các phiên khác. 65 unit test là kết quả của đợt merge 27/12, không phải bộ kiểm thử cuối của Hybrid 28/12. Chưa có kết quả kiểm thử hồi quy đầy đủ của bản Hybrid cuối hoặc B1–B10. Mục tiêu 40% đo tỷ lệ phân loại, không phải tỷ lệ quyền ra quyết định hay accuracy. Log thử nghiệm 78 phút và các lịch sử API mới được nhóm lưu cục bộ, chưa đính kèm repository.
