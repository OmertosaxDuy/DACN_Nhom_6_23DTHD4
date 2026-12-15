# Adaptive Cyber Deception with Hybrid AI Agent

Đồ án xây dựng hệ thống **AI Agent hỗ trợ Adaptive Cyber Deception dựa trên Honeypot**, sử dụng Cowrie Honeypot, các decoy service, Tool API và Local LLM.

## Cài đặt và chạy demo

**Bản demo tích hợp** nằm trên nhánh `tester/two-ssh-routes`. Xem [Hướng dẫn sử dụng dự án](HUONG_DAN_SU_DUNG.md) để tải đúng nhánh, tạo cấu hình, khởi động dịch vụ, mở Dashboard và kiểm tra phiên SSH trên Ubuntu.

> **Lưu ý cho người chạy demo:** Ô **IP nguồn cần điều tra** trên Dashboard là bộ lọc theo IP của máy tạo kết nối SSH, cần chọn đúng theo môi trường lab. Nếu dùng launcher mặc định và demo trên cùng Ubuntu, nhập `127.0.0.1`. Nếu dùng Kali riêng, nhập IP nguồn thực tế của Kali (ví dụ `192.168.255.130`). Đối chiếu cột **IP nguồn** trong Lịch sử Gateway và `DACN_AGENT_SOURCE_IP` trong `.env`. Giá trị `127.0.0.1` chỉ dành cho kết nối nội bộ trên cùng máy, còn IP `192.168.255.130` là ví dụ của môi trường lab trước đây. Nếu chọn sai IP, Dashboard có thể báo chưa có phiên dù Agent vẫn đang hoạt động.

## So sánh Static và Adaptive Honeypot

Nhóm đo 5 phiên SSH trong lab cho mỗi chế độ. Static ghi nhận trung bình **2 lệnh/phiên** và **0,756 giây/phiên**. Adaptive ghi nhận trung bình **3 lệnh/phiên** và **1,022 giây/phiên**.

### Tài liệu và minh chứng dành cho giảng viên

- [Báo cáo thực nghiệm Static–Adaptive (bản cập nhật 10/12/2026)](experiments/EXPERIMENT_REPORT.md)
- [Dữ liệu CSV của 10 phiên SSH](experiments/results/static_vs_adaptive.csv)
- [Video demo sản phẩm trên YouTube](https://youtu.be/zk3xCTRDRx8)
- [Kịch bản demo và minh chứng dashboard](DEMO.md)
- [Bộ ảnh minh chứng thực nghiệm SSH](DEMO.md#bộ-ảnh-minh-chứng-demo-ssh-thật)
- [Bộ ảnh và đối chiếu kịch bản B1–B10](DEMO.md#bộ-ảnh-và-đối-chiếu-kịch-bản-b1b10)
- [PR #3 – Mô hình lựa chọn công cụ, tệp mồi và bổ sung chỉ số thực nghiệm](https://github.com/OmertosaxDuy/DACN_Nhom_6_23DTHD4/pull/3)

Đợt đo bổ sung ngày 10/12/2026 trên Cowrie trực tiếp (5 mẫu cho mỗi chỉ số ở mỗi chế độ) cho kết quả trung vị:

| Chỉ số | Static | Agent đang chạy |
|---|---:|---:|
| Độ trễ banner SSH | 4,06 ms | 5,30 ms |
| Độ trễ phản hồi lệnh SSH | 17,53 ms | 15,12 ms |

Báo cáo lưu toàn bộ số đo và các mốc log kiểm chứng chuyển tuyến từ Decoy sang Cowrie sau khi Agent ghim IP. Khảo sát thăm dò với hai thành viên (bốn lượt đánh giá) ghi nhận ở cả Static và Adaptive 50% xác nhận nhận ra bẫy (1/2), 50% chưa chắc chắn (1/2) và 100% nhận diện trên số câu trả lời dứt khoát (1/1). Kết quả chưa chứng minh Adaptive giảm nhận diện bẫy. Chi tiết đánh giá và giới hạn nằm trong báo cáo. PR #3 đã hợp nhất bản sửa Agent và kết quả bổ sung vào nhánh demo.

## Project Overview

Kiến trúc mục tiêu đặt **AI Deception Agent / Decision Gateway ở phía trước Honeypot và các decoy service**.

AI Agent sử dụng trạng thái hiện tại và feedback từ các chu kỳ trước để quyết định deception strategy trước khi attacker tiếp tục tương tác với môi trường.

Target flow:

```text
Kali Attacker
      ↓
AI Deception Agent / Decision Gateway
      ↓
Honeypot / Decoy Environment
      ↓
Telemetry / Logs
      ↓
Data Pipeline
      ↓
SQLite Database
      ↓
Tool API
      ↓
Observation / Feedback
      └──────────────→ AI Agent
```

Adaptive loop:

```text
Observe → Analyze → Decide → Route/Act → Adapt → Observe Again
```

---

## Core Architecture

```text
Kali Attacker
      ↓
AI Deception Agent / Decision Gateway
      ↓
Honeypot / Decoy Environment
      ↓
Data Pipeline
      ↓
SQLite Database
      ↓
Tool API
      ↓
Feedback to AI Agent
```

Bên trong Hybrid AI Agent:

```text
Observation Builder
        ↓
Derived Facts
        ↓
Evidence Fingerprint
        ↓
Adaptation State
        ↓
Qwen Local LLM
        ↓
Deterministic Policy
        ↓
Validator
        ↓
Action Executor
```

---

## Hybrid AI Agent

AI Agent được thiết kế theo mô hình Hybrid.

### LLM Reasoning Layer

Qwen Local LLM chịu trách nhiệm:

- Behavior analysis
- Risk assessment
- Evidence interpretation
- Strategy recommendation
- Artifact selection

### Deterministic Control Layer

Python chịu trách nhiệm:

- Observation building
- Derived facts
- Evidence fingerprint
- Adaptation state
- Policy enforcement
- Validation
- Duplicate protection
- Controlled execution

LLM không trực tiếp thực thi shell command hoặc thay đổi hệ thống.

---

## Adaptive Decisions

Decision space hiện tại:

```text
observe_only
increase_monitoring
update_artifact
```

Trong đó:

- `observe_only`: không thay đổi môi trường.
- `increase_monitoring`: chuyển monitoring từ normal sang enhanced.
- `update_artifact`: cập nhật tệp mồi trong danh sách cho phép. Một chu kỳ Agent có thể cập nhật nhiều tệp đủ điều kiện.

Gateway SSH lắng nghe trên cổng `2223` và có ba tuyến:

| IP nguồn | Backend |
| --- | --- |
| Có trong `DACN_PREAUTH_TRUSTED_IPS` | Normal `127.0.0.1:2224` |
| Ngoài danh sách tin cậy, chưa được ghim | SSH Decoy `127.0.0.1:2225` |
| IP được Agent hoặc quản trị viên ghim | Cowrie Honeypot `127.0.0.1:2226` |

Thiết lập danh sách IP trong môi trường của `cyber-gateway.service`. Danh sách tin cậy trống đưa phiên chưa được ghim vào SSH Decoy. Agent phân tích telemetry từ cả Decoy và Cowrie. Sau khi IP được ghim, kết nối mới đi tới Cowrie. Dashboard hiển thị backend thực tế từ log Gateway.

**IP nguồn được Agent theo dõi.** `cyber-realtime-agent.service` đọc biến `DACN_AGENT_SOURCE_IP`. Launcher tạo `.env` mặc định là `127.0.0.1` cho demo một máy. Khi biến này chưa được thiết lập, Agent dùng giá trị dự phòng `192.168.255.130`. Nếu lab dùng IP khác, cấu hình theo IP nguồn thực tế và nhập cùng IP vào Dashboard. Sau khi cập nhật cấu hình, khởi động lại Agent và kiểm tra dòng `Attacker identity:` trong journal. Thử một phiên mới để đối chiếu `[SESSION]`, `[TELEMETRY]` và `[TRIGGER]`. Khi khởi động, Agent có thể lấy phiên đã đóng gần nhất làm mốc và chờ phiên mới.

---

## Adaptive Logic

```text
NORMAL MONITORING
       │
       │ strong malicious evidence
       ▼
INCREASE MONITORING
       │
       ▼
ENHANCED MONITORING
       │
       ├── same evidence already adapted
       │          ↓
       │     OBSERVE ONLY
       │
       └── new evidence
                  ↓
            QWEN ANALYSIS
                  ↓
        ┌─────────┴─────────┐
        │                   │
        ▼                   ▼
  OBSERVE ONLY       UPDATE ARTIFACT
```

New evidence không bắt buộc phải dẫn tới `update_artifact`.

Qwen phân tích evidence mới và có thể chọn `observe_only` hoặc `update_artifact`.

---

## Honeypot / Decoy Environment

Các service hiện tại:

```text
Cowrie SSH      : 2222
```

Các interaction được ghi nhận thành telemetry và đưa vào feedback loop.

---

## Evidence-Aware Adaptation

Python tạo derived facts từ telemetry.

Ví dụ:

```text
failed SSH attempts
→ bruteforce_detected
```

```text
successful root login
→ successful_root_login
```

```text
Nmap HTTP probe
→ nmap_http_probe_detected
```

```text
MySQL-related commands
→ attacker_commands_observed
```

Derived facts được hash thành:

```text
Evidence Fingerprint
```

Fingerprint giúp phân biệt:

```text
same evidence
```

và:

```text
new evidence
```

Agent kết hợp fingerprint với deception history để tạo:

```text
same_evidence_already_adapted = true / false
```

---

## Adaptive Artifacts

Các deception artifact hiện được whitelist:

```text
backup_credentials
db_config
cloud_keys
```

Guidance:

```text
Database-related behavior
→ prefer db_config
```

```text
Cloud / AWS behavior
→ prefer cloud_keys
```

```text
Credential / backup behavior
→ prefer backup_credentials
```

Agent xét riêng bằng chứng cho `backup_credentials`, `db_config` và `cloud_keys`. Qwen lựa chọn hành động phòng thủ và có thể đề xuất cập nhật một hoặc nhiều tệp trong danh sách đủ điều kiện, kể cả ở mức rủi ro trung bình. Tên hành động được ánh xạ tới Tool API tương ứng; Dashboard hiển thị endpoint được chọn và kết quả thực thi. Validator kiểm tra đề xuất và Agent thực thi các hành động đã được chấp nhận khi chế độ thực thi được bật. Python tạo nội dung từ mẫu có sẵn và sinh giá trị mồi ngẫu nhiên cho từng lần tạo nội dung.

Xem [luồng cập nhật](WORKFLOW.md#193-cập-nhật-tệp-mồi) và [cách đối chiếu kết quả trên dashboard](DEMO.md#151-đối-chiếu-kết-quả-nhiều-tệp-trên-dashboard).

---

## Technologies

- Python
- Cowrie Honeypot
- Docker / Docker Compose
- FastAPI
- SQLite
- Ollama
- Qwen3 1.7B
- Kali Linux
- Ubuntu Linux

---

## Cấu hình Agent trên máy lab khác

Trong môi trường ảo Python dùng bởi `cyber-realtime-agent.service`, cài các thư viện bằng `python -m pip install -r agent/requirements.txt`.

Dùng `.env.example` làm mẫu nếu chưa có `.env`. Đặt `TOOL_API_BASE_URL` theo địa chỉ Tool API mà Agent có thể truy cập, `OLLAMA_HOST` theo máy chạy Ollama, và `OLLAMA_MODEL` theo tên model đã tải. `TOOL_API_KEY` phải khớp với Tool API. Biến môi trường của service được ưu tiên trước giá trị trong `.env`. Khởi động lại service sau khi đổi cấu hình.

## Mở dashboard Mạng Mồi

Chạy từ thư mục gốc của nhánh `tester/two-ssh-routes` trên máy Ubuntu của lab.

```bash
python -m pip install -r dashboard/requirements.txt
python -m streamlit run demo_ui.py --server.address 127.0.0.1 --server.port 8501
```

Dashboard hiển thị phiên Cowrie, kết quả phân tích và lịch sử cập nhật tệp mồi. Để xem nội dung trước và sau, build lại Tool API từ cùng nhánh. Các sự kiện cũ có thể chỉ có lịch sử cập nhật. Kết quả trước/sau chỉ có khi Tool API đã lưu bản nội dung của sự kiện.

## Documentation

- [System & AI Agent Workflow](WORKFLOW.md)
- [System Architecture](ARCHITECTURE.md)
- [Demo Scenarios](DEMO.md)

---

## Team Members

- Lê Duy
- Lê Phi Hoàng
- Phạm Nhật Huy

## Project Structure

```text
cyper_deception_agent/
├── agent/
├── agent_integration/
├── cowrie/
├── data_pipeline/
├── tool_api/
├── docker-compose.yml
├── TOOL_API.md
├── WORKFLOW.md
├── ARCHITECTURE.md
├── DEMO.md
├── .env.example
├── .gitignore
└── README.md
```

---

## Current Prototype Status

Prototype hiện tại đã triển khai thành công feedback-driven adaptive loop:

```text
Attacker
   ↓
Cowrie / Decoy
   ↓
Telemetry
   ↓
AI Agent
   ↓
Adaptive Action
   ↓
Environment Updated
```

Các thành phần đã hoạt động:

- Cowrie telemetry
- Decoy telemetry
- Data Pipeline
- SQLite
- Tool API
- Observation Builder
- Derived Facts
- Evidence Fingerprint
- Adaptation State
- Qwen Local LLM
- Deterministic Policy
- Validator
- Action Executor
- Increase Monitoring
- Update Artifact
- Duplicate Protection

---

## Verified Demo Scenarios

### Scenario 1

```text
Normal monitoring
+
strong malicious evidence
→ increase_monitoring
```

### Scenario 2

```text
Enhanced monitoring
+
same evidence already adapted
→ observe_only
```

### Scenario 3

```text
Enhanced monitoring
+
new database-related evidence
→ Qwen analysis
→ update_artifact
→ db_config
```

---

## Target Architecture

Mục tiêu tiếp theo là đưa AI Agent thành inline Decision Gateway:

```text
Attacker
   ↓
AI Decision Gateway
   ↓
Honeypot / Decoy Environment
```

Khi đó mọi attacker interaction sẽ được AI control layer phân tích và điều phối trước khi đi vào deception environment.

Các capability mục tiêu:

- Inline traffic interception
- Dynamic decoy routing
- Deception profile selection
- Service redirection
- Context-aware deception strategy
- Continuous feedback adaptation

---

## Safety Design

Hệ thống không sử dụng:

```text
LLM
 ↓
Unrestricted command execution
```

Mà sử dụng:

```text
LLM
 ↓
Structured Recommendation
 ↓
Deterministic Policy
 ↓
Validation
 ↓
Whitelisted Action
 ↓
Controlled Environment Change
```

Điều này giúp giữ AI Agent trong phạm vi:

- kiểm soát được
- giải thích được
- kiểm thử được
- tái hiện được
- giới hạn action rõ ràng

---

## Design Goal

Mục tiêu cuối cùng của hệ thống là kết hợp:

```text
AI-driven deception control
+
Honeypot interaction
+
telemetry feedback
+
evidence-aware adaptation
+
restricted action space
```

để xây dựng một nền tảng Adaptive Cyber Deception có khả năng thay đổi deception strategy theo attacker behavior qua từng chu kỳ.
