# Demo Scenarios

**Bộ ảnh minh chứng demo SSH thật (9 ảnh):** [Xem bộ ảnh ở cuối tài liệu](#bộ-ảnh-minh-chứng-demo-ssh-thật). Gồm tổng quan, Decoy, phân tích Agent, ghim IP, Cowrie, Normal và cập nhật tệp mồi.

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

### 15.1. Đối chiếu kết quả nhiều tệp trên dashboard

Dùng một phiên kiểm thử của Cowrie có telemetry ghi nhận tương tác với nhiều tệp mồi. Để quan sát cập nhật nhiều tệp trong một chu kỳ, từng tệp cần có bằng chứng nghi vấn phù hợp chưa được áp dụng. Agent realtime cần bật chế độ thực thi.

1. Trong **Điều tra phiên**, chọn đúng IP nguồn và ID phiên. Mở **Lệnh & telemetry** để đối chiếu lệnh đã ghi nhận. ID phiên giúp phân biệt các lượt demo của cùng IP.
2. Mở **Phân tích Agent**, chọn **Chu kỳ phân tích** tương ứng rồi xem bảng **Tệp mồi**, **Kết quả**, **Mã sự kiện** trong **Kết quả Agent**. Khi Qwen đề xuất cả ba tệp `db_config`, `cloud_keys` và `backup_credentials` và Validator chấp nhận, bảng sẽ có kết quả riêng cho từng tệp. Ghi lại ID phiên và mã chu kỳ cùng với kết quả.
3. Mở **Deception timeline → Thay đổi tệp mồi**. Đối chiếu mã sự kiện của các dòng báo thành công rồi chọn từng dòng để xem nội dung trước và sau. Dòng **Chưa xác minh thay đổi** cần có bản ghi tương ứng trong lịch sử trước khi dùng làm minh chứng.

**Ảnh minh chứng chu kỳ.** Chụp ID phiên, chu kỳ phân tích đang chọn và bảng kết quả từng tệp trong cùng khung hình.

<!-- Chèn ảnh bảng kết quả từng tệp của một chu kỳ tại đây. -->

**Ảnh minh chứng nội dung.** Chụp bảng lịch sử cập nhật cùng phần nội dung trước và sau của tệp đang chọn. Giữ lại mã sự kiện để đối chiếu với ảnh chu kỳ.

Các ảnh dưới đây minh họa nội dung trước và sau khi cập nhật từng tệp mồi. Hai ảnh `cloud_keys` và `backup_credentials` chụp ngày 14/12/2026, cùng phiên kích hoạt, hiển thị ba bản ghi `update_artifact` thành công cho `db_config`, `cloud_keys` và `backup_credentials` tại 08:17:17 (giờ Việt Nam). Ảnh nội dung trước/sau của `db_config` thuộc lượt demo riêng ngày 11/12/2026. Các trường mật khẩu và khóa trong ảnh là dữ liệu mồi giả lập.

**`backup_credentials` – cập nhật ngày 14/12/2026.** Giá trị `BACKUP_PASSWORD` thay đổi, các trường cấu hình và đường dẫn manifest giữ nguyên.

![Nội dung backup_credentials trước và sau khi cập nhật trong Deception timeline](docs/images/demo/backup-credentials-before-after.webp)

**`db_config` – minh chứng cập nhật ngày 11/12/2026.** Dashboard hiển thị giá trị `DB_PASSWORD` của tệp mồi giả lập thay đổi, cùng bảng diễn biến phiên và mốc Tool API ghi cập nhật lúc 21:45:36. Các giá trị trong ảnh là dữ liệu mồi dùng cho lab.

![Nội dung db_config trước và sau khi cập nhật ngày 11/12/2026](docs/images/demo/db-config-before-after.webp)

**`cloud_keys` – cập nhật ngày 14/12/2026.** Giá trị `SECRET_ACCESS_KEY` thay đổi, các trường cấu hình lưu trữ giữ nguyên.

![Nội dung cloud_keys trước và sau khi cập nhật trong Deception timeline](docs/images/demo/cloud-keys-before-after.webp)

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

## So sánh Static và Adaptive Honeypot

Nhóm đo 5 phiên SSH trong lab cho mỗi chế độ. Static ghi nhận trung bình **2 lệnh/phiên** và **0,756 giây/phiên**. Adaptive ghi nhận trung bình **3 lệnh/phiên** và **1,022 giây/phiên**.

- [Báo cáo thực nghiệm và bảng kết quả](experiments/EXPERIMENT_REPORT.md#4-kết-quả-thực-nghiệm)
- [Dữ liệu CSV của 10 phiên SSH](experiments/results/static_vs_adaptive.csv)

Các số liệu trên đo số lệnh và thời lượng phiên SSH. Tỷ lệ nhận diện bẫy và độ trễ phản hồi chưa có trong bộ dữ liệu này.

## Minh chứng mô hình chọn công cụ và tệp mồi

Mở Dashboard, chọn đúng phiên Cowrie và mở tab **Phân tích Agent**. Trong mục **Quyết định của mô hình**, đối chiếu các phần sau với cùng ID phiên:

1. **Hành vi quan sát trong phiên** hiển thị lệnh và nhãn hành vi.
2. **Truy vấn bổ sung** hiển thị tên công cụ đọc bằng chứng khi mô hình yêu cầu, lý do, trạng thái và dữ liệu trả về. Khi bằng chứng ban đầu đã đủ, mô hình có thể đề xuất trực tiếp và mục này hiện **Không có**.
3. **Qwen đề xuất** hiển thị hành động và những tệp mồi do mô hình chọn. Chính sách kiểm tra đề xuất theo bằng chứng của phiên trước khi Agent thực thi.
4. **Agent thực thi** và **Deception timeline** hiển thị kết quả. Dùng ID sự kiện để đối chiếu từng tệp đã cập nhật.

Để minh chứng việc tự chọn công cụ, dùng một lượt lab có tên công cụ thật trong mục truy vấn bổ sung và có trạng thái hoàn thành. Video hiện tại là bằng chứng cho phiên lab và các lần cập nhật tệp trong bản đã quay.

### Kiểm thử có kiểm soát lựa chọn công cụ của Qwen (15/12/2026)

Phiên Cowrie `db93e7158b9c`, IP nguồn `192.168.255.130`, chu kỳ `e281e5d8` (14:16:02 giờ Việt Nam). Mô hình `qwen3:1.7b` lựa chọn công cụ đọc bằng chứng trong số `check_bruteforce` và `get_decoy_activity`.

| Nội dung | Kết quả |
| --- | --- |
| Công cụ được Qwen chọn | `check_bruteforce` |
| Lý do truy vấn | Phiên đăng nhập root đã thành công, thông tin về brute force chưa được ghi nhận trong quan sát ban đầu; mô hình cần đối chiếu bằng chứng. |
| Trạng thái truy vấn | `completed` |
| Dữ liệu Tool API trả về | `bruteforce_detected=true`, `failed_ssh_attempts=605` (tích lũy theo IP, không phải số lượt thất bại riêng của phiên) |
| Đề xuất cuối | `update_artifact`, tệp `db_config` |
| Validator | `accepted` (đối chiếu log Terminal cùng lượt kiểm thử) |
| Điểm rủi ro | 40 (medium) |
| Thời gian lựa chọn phản hồi | 2,813 giây |
| Thực thi | Chưa thực thi, `EXECUTE_ACTIONS=False` |

![Dashboard ghi nhận Qwen lựa chọn check_bruteforce, kết quả truy vấn và đề xuất cập nhật db_config trong chu kỳ kiểm thử e281e5d8](docs/demo/qwen-tool-selection-controlled.webp)

**Phạm vi minh chứng:** Trong lượt kiểm thử này, đầu ra bước đầu được giới hạn ở hành động `read_evidence` để đánh giá khả năng lựa chọn giữa hai công cụ; tên công cụ và lý do do Qwen sinh ra. Tool API đọc dữ liệu lab thực tế, sau đó mô hình tiếp tục đưa ra đề xuất và Validator kiểm tra. Lượt kiểm thử tắt thực thi và không cập nhật tệp mồi. Minh chứng xác nhận khả năng lựa chọn, sử dụng công cụ và xử lý kết quả trong điều kiện có kiểm soát; việc mô hình tự quyết định có truy vấn bổ sung trong chế độ vận hành tự nhiên cần minh chứng riêng.

## Video demo

[Xem video demo DACN trên YouTube](https://youtu.be/zk3xCTRDRx8)

---

## Bộ ảnh minh chứng demo SSH thật

Ảnh 01, 02 và 04–07 thuộc lượt demo ngày 04/12/2026; ảnh 03 là minh chứng mới ngày 15/12/2026, ảnh 08 thuộc lượt ngày 11/12/2026, theo giờ Việt Nam. Ảnh 02, 03 và 08 thuộc các lượt riêng; ảnh 04–06 đối chiếu cùng chuỗi chuyển tuyến từ Decoy sang Cowrie. Thông tin xác thực trong ảnh là dữ liệu mồi của lab.

### 01 · Tổng quan trước lượt quay

Tool API, Agent và Gateway sẵn sàng. Dashboard hiển thị cả ba tuyến và cho thấy IP `192.168.255.130` chưa được bật chuyển hướng sang Cowrie ở thời điểm chụp.

![Tổng quan trước lượt quay](docs/demo/01-overview.webp)

### 02 · SSH thật và vào Decoy

Gateway ghi kết nối từ `192.168.255.130:52947` vào SSH Decoy `2225` lúc **15:16:54**. Bản ghi Cowrie cùng IP, cổng nguồn và thời điểm có sự kiện `cowrie.login.success` thuộc phiên `1a26004a4320`.

![Gateway ghi kết nối vào SSH Decoy](docs/demo/02-ssh-decoy.webp)

![Cowrie xác nhận đăng nhập của phiên Decoy](docs/demo/02-ssh-decoy-login.webp)

### 03 · Chu kỳ phân tích của phiên

Ảnh ngày 15/12/2026 ghi nhận một chu kỳ phân tích **26 lệnh** (22 Rule, 4 LLM, 0 Cache), thời gian phân tích **64,39 giây** và điểm rủi ro **100**. Agent đã thực thi cập nhật ba tệp mồi `backup_credentials`, `db_config` và `cloud_keys` với mã sự kiện lần lượt **194, 195 và 196**. Lý do nhận diện lệnh đọc tệp `db_config` được hiển thị bằng tiếng Việt. Ảnh không hiển thị ID phiên và mã chu kỳ; đây là lượt thực nghiệm riêng với chu kỳ 43,06 giây ngày 04/12 đã ghi trong báo cáo.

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

![Nội dung db_config trước và sau khi Tool API cập nhật, cùng diễn biến phiên Cowrie](docs/images/demo/db-config-before-after.webp)

Xem thêm [minh chứng cập nhật cloud_keys và backup_credentials ngày 14/12/2026](#151-đối-chiếu-kết-quả-nhiều-tệp-trên-dashboard) cùng bảng ghi nhận ba cập nhật thành công.

## Bộ ảnh và đối chiếu kịch bản B1–B10

Kịch bản từ [nhánh docs/demo-b1-b10](https://github.com/OmertosaxDuy/DACN_Nhom_6_23DTHD4/blob/docs/demo-b1-b10/WORKFLOW.md#44-demo-b1-b10), gồm đủ 10 bước kiểm thử trên VM Tester. Các bước B8–B9 dùng Gateway SSH Decoy và cơ chế ghim IP của Agent. Kết nối SSH trong lab đi qua Gateway cổng `2223`.

![Menu bộ demo của nhóm, từ B1 Recon đến B10 Verification](docs/demo/00-menu-b1-b10.png)

### B1 · Recon — Khám phá dịch vụ

- **Thực hiện:** Chọn B1 trong bộ demo để kiểm tra các dịch vụ trong lab.
- **Đối chiếu:** Kết quả khám phá dịch vụ, dòng nhận diện Gateway và cổng `2223` nếu có.
- **Ảnh riêng cần tập hợp:** `docs/demo/01-recon.png`.

### B2 · Brute Force — Mô phỏng ngoại tuyến

- **Thực hiện:** Chọn B2 để chạy kịch bản mô phỏng ngoại tuyến.
- **Đối chiếu:** Kết quả có nhãn `Offline simulation` hoặc `No SSH requests`. Che mật khẩu mẫu trong ảnh.
- **Ảnh riêng cần tập hợp:** `docs/demo/02-brute-force-offline.png`.

### B3 · SSH Login — Hai tuyến đăng nhập SSH

- **B3A:** IP tin cậy (ví dụ `192.168.255.50`) đăng nhập tài khoản lab `labuser` bằng khóa. Đối chiếu log `allow_normal` về backend Normal `2224`.
- **B3B:** IP ngoài danh sách tin cậy (ví dụ `192.168.255.130`) kết nối SSH lab. Đối chiếu tuyến thực tế cùng sự kiện đăng nhập của backend. IP chưa được ghim thường được đưa vào SSH Decoy `2225`.
- **Minh chứng đang có:** [Tuyến Normal](docs/demo/07-normal-optional.webp), [Gateway vào Decoy](docs/demo/02-ssh-decoy.webp), [Cowrie xác nhận đăng nhập](docs/demo/02-ssh-decoy-login.webp).
- **Ảnh riêng của bộ demo cần tập hợp:** `docs/demo/03a-ssh-trusted.png`, `docs/demo/03b-ssh-untrusted.png`.

### B4 · Transfer — Ghi nhận truyền tệp

- **Thực hiện:** Chọn B4 để kiểm thử truyền tệp vô hại trong lab.
- **Đối chiếu:** Kết quả với tệp thử và sự kiện Cowrie tương ứng. Ghi trạng thái quan sát được, ví dụ đã ghi nhận yêu cầu hoặc hoàn tất.
- **Ảnh riêng cần tập hợp:** `docs/demo/04-transfer.png`.

### B5 · Execution Marker — Ghi nhận dấu hiệu thực thi

- **Thực hiện:** Chọn B5 để chạy bài kiểm thử dấu hiệu thực thi trong shell giả.
- **Đối chiếu:** Dấu hiệu của bài kiểm thử và bản ghi telemetry thuộc cùng phiên.
- **Ảnh riêng cần tập hợp:** `docs/demo/05-execution-marker.png`.

### B6 · Session — Theo dõi phiên

- **Thực hiện:** Chọn B6 và mở phần điều tra phiên Cowrie trên Dashboard.
- **Đối chiếu:** IP nguồn, session ID, mốc mở phiên và mốc đóng nếu đã có.
- **Minh chứng đang có:** [Nhật ký phiên SSH mới trong Cowrie](docs/demo/06-cowrie-session.webp), [timeline phiên trong ảnh cập nhật tệp mồi](docs/images/demo/db-config-before-after.webp).
- **Ảnh riêng cần tập hợp:** `docs/demo/06-session.png`.

### B7 · Discovery — Phân tích hành vi

- **Thực hiện:** Chọn B7 để kiểm thử hành vi khám phá trong lab và quan sát Agent.
- **Đối chiếu:** Tab **Lệnh & telemetry** và kết quả phân loại trong **Phân tích Agent**, theo cùng session ID.
- **Minh chứng đang có:** [Chu kỳ phân tích kết hợp Rule và LLM, kết quả thực thi ba tệp mồi](docs/demo/03-agent-cycle.webp).
- **Ảnh riêng cần tập hợp:** `docs/demo/07-discovery.png`.

### B8 · Decoy Routing — Chuyển vào SSH Decoy

- **Thực hiện:** Chọn B8 để kiểm tra tuyến của IP ngoài danh sách tin cậy trước khi Agent ghim.
- **Đối chiếu:** Gateway ghi `route_to_decoy` tới SSH Decoy `2225` cho IP nguồn thực tế.
- **Minh chứng đang có:** [Gateway ghi nhận kết nối vào SSH Decoy](docs/demo/02-ssh-decoy.webp).
- **Ảnh riêng cần tập hợp:** `docs/demo/08-route-decoy.png`.

### B9 · Cowrie Routing — Ghim IP và chuyển sang Honeypot

- **Thực hiện:** Chọn B9 để kiểm tra kết quả ghim IP và tuyến của một kết nối mới từ cùng IP.
- **Đối chiếu:** Agent hoặc trang Điều phối IP hiển thị IP, phiên kích hoạt và giờ ghim. Gateway ghi `route_to_honeypot`, `reason=agent_pin`, backend `2226` cho kết nối mới. Ghi session ID mới nếu có.
- **Minh chứng đang có:** [Mốc ghim IP](docs/demo/04-pin-evidence.webp), [Gateway chuyển sang Cowrie](docs/demo/05-gateway-cowrie.webp), [phiên SSH mới trong Cowrie](docs/demo/06-cowrie-session.webp).
- **Ảnh riêng cần tập hợp:** `docs/demo/09a-agent-pin.png`, `docs/demo/09b-route-cowrie.png`.

### B10 · Verification — Kiểm chứng cập nhật tệp mồi

- **Thực hiện:** Chọn B10 để kiểm chứng kết quả thích ứng của Agent.
- **Đối chiếu trên Dashboard:** Mở **Deception timeline → Thay đổi tệp mồi** tại cổng `8501`, chọn dòng cập nhật và xem hai cột **Trước / Sau**, tên tệp, giờ áp dụng và timeline phiên.
- **Đối chiếu trong phiên:** Đọc lại cùng tệp mồi trong shell giả Cowrie, so sánh nội dung với cột **Sau** và ghi mã phiên dùng để xác minh.
- **Minh chứng cập nhật đang có:** [db_config](docs/images/demo/db-config-before-after.webp), [cloud_keys](docs/images/demo/cloud-keys-before-after.webp), [backup_credentials](docs/images/demo/backup-credentials-before-after.webp). Xem [chi tiết về các lần cập nhật](#151-đối-chiếu-kết-quả-nhiều-tệp-trên-dashboard).
- **Ảnh riêng cần tập hợp:** `docs/demo/10a-artifact-before-after.png`, `docs/demo/10b-cowrie-readback.png`.

### Lưu ý khi đối chiếu kết quả

- B8 và B9 sử dụng cùng IP nguồn nhưng là hai kết nối khác nhau. Đối chiếu thời điểm ghim và kết nối mới.
- B10 đối chiếu giờ Tool API cập nhật với phiên Cowrie thực sự dùng để đọc lại. Nếu chỉ có `observe_only` hoặc đề xuất, ghi đúng trạng thái trong chú thích.
- IP trong các ảnh là ví dụ của môi trường lab. Khi dùng launcher trên cùng Ubuntu, đối chiếu IP `127.0.0.1` nếu Gateway thực sự ghi nhận IP này.
- Giữ IP lab, thời gian và mã phiên trong ảnh. Che API key, mật khẩu quản trị và khóa riêng. 
- Các ảnh liên kết ở mỗi bước là minh chứng thực nghiệm hiện có, thuộc các lượt kiểm thử khác nhau. Những tên ảnh riêng nêu trên là vị trí tập hợp theo checklist gốc và chưa có đủ trên GitHub.

