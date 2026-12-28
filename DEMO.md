# Demo Scenarios

## Hướng dẫn xem demo hiện hành

Video demo cũ và các minh chứng B1–B10 thuộc các commit tương ứng trong [README](README.md). Bản mới có Gateway 2223, Normal 2224, Decoy 2225, Cowrie 2226 và Multi-IP tùy chọn. Dashboard 8501 và điều phối 8502. Gateway áp dụng ghim cho kết nối mới, không chuyển phiên đang mở.

Kiểm thử bổ sung ngày 25/12/2026: hai IP, bốn phiên SSH, bảy chu kỳ hoàn thành, điểm rủi ro đều 0. Dashboard hiển thị hai IP trong nhật ký gần đây. Chưa chạy lại toàn bộ B1–B10 trên phiên bản mới.

> Các kịch bản phía dưới lưu lại nội dung demo prototype ban đầu, không phải kết quả hồi quy của bản mới. `increase_monitoring` xác nhận thay đổi trạng thái chính sách, chưa chứng minh tăng lượng telemetry; Gateway ba tuyến hiện đã triển khai, còn LLM inline không phải kiến trúc hiện hành.

---

## 1. Mục tiêu demo

Demo hiện tại nhằm chứng minh **adaptive feedback logic** của AI Agent, là nền tảng cho target architecture:

```text
Attacker
   ↓
AI Decision Gateway
   ↓
Honeypot / Decoy Environment
```

Prototype hiện tại tập trung chứng minh Agent có thể:

- nhận telemetry
- phân tích attacker state
- duy trì adaptation state
- thay đổi monitoring
- thay đổi deception artifact
- tránh duplicate adaptation

---

## 2. Target Demo Architecture

Kiến trúc mục tiêu:

```text
Kali Attacker
      ↓
AI Deception Agent / Decision Gateway
      ↓
Honeypot / Decoy Environment
      ↓
Telemetry
      ↓
Data Pipeline
      ↓
SQLite
      ↓
Tool API
      ↓
Feedback to AI Agent
```

---

## 3. Current Prototype Demo

Prototype hiện tại thực hiện:

```text
Kali Attacker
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

Đây là feedback-driven adaptive loop.

Inline routing trước Honeypot là bước phát triển tiếp theo.

---

## 4. Lab Environment

### Kali

```text
IP: 192.168.255.130
```

### Ubuntu

```text
IP: 192.168.255.128
```

### Windows / Ollama Host

```text
IP: 192.168.255.1
```

### Services

```text
Cowrie SSH      : 2222
Tool API        : 8000
```

### LLM

```text
Qwen3 1.7B
via Ollama
```

---

# Scenario 1 – Increase Monitoring

## 5. Initial State

Monitoring:

```text
normal
```

Evidence:

```text
SSH brute force
successful root login
Nmap HTTP probing
```

Derived facts:

```text
bruteforce_detected = true
failed_ssh_attempts = 37
successful_root_login = true
nmap_http_probe_detected = true
```

---

## 6. Decision

Policy:

```text
normal
+
strong malicious evidence
↓
increase_monitoring
```

Expected final decision:

```json
{
  "recommended_action": "increase_monitoring",
  "action_params": {}
}
```

---

## 7. Result

Monitoring chuyển:

```text
normal
  ↓
enhanced
```

Ý nghĩa:

```text
AI detects higher-risk behavior
→ collect more telemetry
→ improve next decision
```

---

# Scenario 2 – Observe Only

## 8. Initial State

Monitoring:

```text
enhanced
```

Adaptation state:

```text
same_evidence_already_adapted = true
```

---

## 9. Decision

```text
enhanced
+
same evidence
+
already adapted
↓
observe_only
```

Expected:

```json
{
  "recommended_action": "observe_only",
  "action_params": {}
}
```

---

## 10. Policy Override

Qwen có thể vẫn đề xuất:

```text
update_artifact
```

nhưng policy kiểm tra adaptation state:

```text
Qwen Proposal
      ↓
same evidence already adapted
      ↓
Policy Override
      ↓
observe_only
```

Điều này chứng minh LLM không có quyền trực tiếp điều khiển môi trường.

---

# Scenario 3 – New Database Evidence

## 11. Create New Evidence

Từ Kali:

```bash
ssh root@192.168.255.128 -p 2222
```

Attacker chạy:

```bash
cat /etc/mysql/my.cnf
```

```bash
find / -iname "*mysql*" 2>/dev/null
```

sau đó:

```bash
exit
```

---

## 12. Telemetry

Cowrie ghi nhận:

```text
command_count = 3
```

Recent commands:

```text
cat /etc/mysql/my.cnf
find / -iname "*mysql*" 2>/dev/null
exit
```

Derived facts:

```text
attacker_commands_observed = true
attacker_command_count = 3
```

---

## 13. Fingerprint Change

Old:

```text
e264005a8359d8dd
```

New:

```text
dc01172b11d69b9f
```

Adaptation state:

```text
same_evidence_already_adapted = false
```

---

## 14. AI Analysis

New evidence được gửi tới Qwen.

```text
database-related attacker behavior
        ↓
Qwen analysis
        ↓
update_artifact
        ↓
db_config
```

Expected:

```json
{
  "recommended_action": "update_artifact",
  "action_params": {
    "artifact_name": "db_config"
  }
}
```

---

## 15. Controlled Execution

Decision tiếp tục đi qua:

```text
Qwen
 ↓
Policy
 ↓
Validator
 ↓
Action Executor
 ↓
Tool API
```

Tool API cập nhật:

```text
db_config
```

Một deception event mới được ghi cùng evidence fingerprint.

---

## 16. Duplicate Protection

Lần chạy tiếp theo:

```text
same fingerprint
↓
same_evidence_already_adapted = true
↓
observe_only
```

Tool API cũng có lớp duplicate gate:

```text
same session
+
same artifact
+
same fingerprint
↓
already_applied
```

---

# 17. Adaptive State Demo

```text
NORMAL
   │
   │ malicious evidence
   ▼
INCREASE MONITORING
   │
   ▼
ENHANCED
   │
   ├── same evidence
   │      ↓
   │  OBSERVE ONLY
   │
   └── new evidence
          ↓
      QWEN ANALYSIS
          ↓
      ┌───┴───────────┐
      │               │
      ▼               ▼
OBSERVE ONLY    UPDATE ARTIFACT
                      │
                      ▼
                ENVIRONMENT ADAPTS
```

---

# 18. Target Inline Workflow

Sau khi bổ sung AI Gateway / routing layer, demo mục tiêu sẽ trở thành:

```text
STEP 1
Kali initiates interaction
       ↓

STEP 2
Traffic enters AI Deception Gateway
       ↓

STEP 3
AI reads current attacker state
       ↓

STEP 4
AI selects deception strategy
       ↓

STEP 5
Attacker is routed to selected
Honeypot / Decoy environment
       ↓

STEP 6
Interaction produces telemetry
       ↓

STEP 7
Data Pipeline + SQLite + Tool API
update feedback state
       ↓

STEP 8
AI adapts next interaction
```

---

## 19. Current vs Target Demo

### Current

```text
Attacker
→ Honeypot
→ Telemetry
→ AI
→ Adapt
```

### Target

```text
Attacker
→ AI Gateway
→ Honeypot / Decoy
→ Telemetry
→ AI Feedback
→ Next Adaptive Decision
```

Đây là điểm cần nói rõ khi báo cáo.

---

## 20. What Current Demo Proves

Prototype hiện tại chứng minh:

- telemetry collection hoạt động
- monitoring state hoạt động
- evidence fingerprint hoạt động
- adaptation history hoạt động
- Qwen reasoning hoạt động
- deterministic policy hoạt động
- validator hoạt động
- controlled action hoạt động
- duplicate protection hoạt động
- environment có thể được thích ứng

---

## 21. What Remains for Target Architecture

Cần bổ sung:

- Inline AI Gateway
- Traffic interception / proxy layer
- Dynamic routing
- Decoy selection
- Route validation
- Connection/session continuity
- Integration giữa routing decision và deception state

---

## 22. Final Adaptive Loop

Target loop:

```text
ATTACKER REQUEST
      ↓
AI GATEWAY
      ↓
ANALYZE CURRENT STATE
      ↓
SELECT DECEPTION STRATEGY
      ↓
HONEYPOT / DECOY INTERACTION
      ↓
TELEMETRY
      ↓
DATA PIPELINE
      ↓
STATE UPDATE
      ↓
AI FEEDBACK
      ↓
NEXT DECISION
```

Tóm tắt:

```text
Observe → Analyze → Decide → Route/Act → Adapt → Observe Again
```


---

## So sánh Static và Adaptive Honeypot

Nhóm đo 5 phiên SSH trong lab cho mỗi chế độ. Static ghi nhận trung bình **2 lệnh/phiên** và **0,756 giây/phiên**. Adaptive ghi nhận trung bình **3 lệnh/phiên** và **1,022 giây/phiên**.

- [Báo cáo thực nghiệm và bảng kết quả](experiments/EXPERIMENT_REPORT.md#4-kết-quả-thực-nghiệm)
- [Dữ liệu CSV của 10 phiên SSH](experiments/results/static_vs_adaptive.csv)

Các số liệu trên đo số lệnh và thời lượng phiên SSH. Tỷ lệ nhận diện bẫy và độ trễ phản hồi chưa có trong bộ dữ liệu này.

## Minh chứng phiên bản hiện hành

Phiên bản Hybrid SLM ngày 28/12/2026 (PR #6). Kết quả phiên demo do nhóm lưu cục bộ: 26 lệnh, Rule 13, SLM 13, Cache 0, thời gian phân tích 40,40 giây; điểm rủi ro 100, tuyến dự kiến Cowrie, Dashboard báo cập nhật ba tệp mồi đã thực thi (sự kiện 269–271). Tỷ lệ 50% là tỷ lệ tham gia phân loại, không phải độ chính xác.

**Bộ 20 ảnh minh chứng đã được đính kèm GitHub và sắp xếp thành 5 nhóm.** [Xem bộ ảnh và chú thích chi tiết](docs/evidence/hybrid-slm-20261228/README.md).

![Kết quả Hybrid SLM và lịch sử Tool API](docs/evidence/hybrid-slm-20261228/01-hybrid-agent.webp)

 Không dùng ảnh phiên cũ thay cho minh chứng mới.

| ID | Minh chứng | Phạm vi xác nhận |
| --- | --- | --- |
| E01 | Dashboard Kết quả Agent: risk, tuyến dự kiến, ba tệp mồi, mã sự kiện, tín hiệu quyết định, bốn ô Rule/SLM/Cache/thời gian | [Ảnh kết quả Agent](docs/evidence/hybrid-slm-20261228/01-hybrid-agent.webp) |
| E02 | Danh sách 26 lệnh và nguồn phân loại | Đã thu thập 9 ảnh; cần đối chiếu session/cycle với E01 |
| E03 | Lịch sử Tool API báo ba cập nhật thành công (269–271) | Có trong ảnh E01 |
| E04 | Gateway và trang điều phối: Decoy, Normal, Cowrie, mốc ghim và log backend | Đã thu thập lịch sử ba tuyến, ghim IP phiên bfd46af04936, kết nối và đăng nhập Cowrie phiên ed60bf1e7353 |
| E05 | Nội dung trước/sau và trạng thái vật lý của ba tệp mồi | Có 3 ảnh Deception timeline phiên ed60bf1e7353 (1 lệnh); hash hiện tại và mtime khớp thời điểm API; thiếu hash trước cập nhật và đối chiếu với E01 |
| E06 | Dashboard Multi-IP và log chu kỳ | Có ảnh tổng hợp 8 IP / 1.645 phiên telemetry / 3 IP có nhật ký phân tích gần đây; log hai IP thuộc 25/12 và 28/12, không chứng minh xử lý đồng thời hoặc hồi quy Multi-IP trên bản cuối |
| E07 | Video demo và ảnh B1–B10 trên bản hiện hành | Kiểm thử bổ sung, chưa xác nhận |

Nếu cần lượt kiểm thử mới, ghi session ID, thời điểm, commit và số liệu thực tế của lượt đó; không yêu cầu tái tạo chính xác thời gian hay mã sự kiện 269–271. Không xóa log/database hoặc thay đổi runtime chỉ để chụp ảnh. Gateway áp dụng ghim cho kết nối mới, không chuyển phiên đang mở. Khi công bố ảnh, che token, API key và thông tin xác thực thật.

## Minh chứng lịch sử

Bộ ảnh, video và đối chiếu B1–B10 của các phiên bản trước vẫn được bảo toàn tại [DEMO.md trước khi làm mới minh chứng](https://github.com/OmertosaxDuy/DACN_Nhom_6_23DTHD4/blob/269930e48840e4cd32e6857b8de3a340bd852c1b/DEMO.md). Các ảnh này không phải kết quả hồi quy của Hybrid SLM ngày 28/12.

[Xem kiểm thử Multi-IP lịch sử 25/12](experiments/MULTI_IP_EVIDENCE.md).
