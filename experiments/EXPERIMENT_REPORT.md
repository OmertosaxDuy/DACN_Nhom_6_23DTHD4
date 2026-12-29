# BÁO CÁO THỰC NGHIỆM STATIC VS ADAPTIVE CYBER DECEPTION

> **Minh chứng lịch sử:** Các kết quả và ảnh bên dưới thuộc phiên bản thực nghiệm được ghi ngày/commit tương ứng, không phải phép kiểm thử hồi quy của Hybrid SLM ngày 28/12/2026. Xem [checklist minh chứng hiện hành](../DEMO.md#minh-chứng-phiên-bản-hiện-hành).

## Phạm vi phiên bản

Phép đo Static/Adaptive dưới đây thuộc phiên bản thực nghiệm [3ddd386](https://github.com/OmertosaxDuy/DACN_Nhom_6_23DTHD4/commit/3ddd3861400b61132b5de5ef9477a60e5aafdb76). Warm-up hoàn tất trước năm phiên đo Adaptive. Những giới hạn về cập nhật sau phiên và backend mô tả bối cảnh phép đo cũ, không phải giới hạn tuyệt đối của phiên bản hiện hành: Agent mới có thể xử lý lệnh khi phiên còn mở và Gateway có ba tuyến.

### Đối chứng và diễn giải

Chênh lệch số lệnh và thời lượng chưa tách được tác động của quyết định AI khỏi nội dung chỉ dẫn. Cần thêm nhóm Static có sẵn chỉ dẫn manifest. Kết quả không đại diện cho kẻ tấn công thật.

### Kiểm thử Multi-IP bổ sung (25/12/2026)

| IP | Phiên | Số lệnh mỗi chu kỳ | Độ trễ (giây) |
|---|---|---|---|
| 192.168.255.130 | 4dfdd17478c8 | 0 | 0,14 |
| 192.168.255.130 | 965e89494a8f | 0 | 0,18 |
| 192.168.255.130 | 50e616d5a294 | 1 / 3 / 4 | 0,22 / 0,12 / 0,13 |
| 192.168.255.1 | 6083122665f3 | 1 / 7 | 12,68 / 39,00 |

Bảy chu kỳ hoàn thành, bốn phiên, hai IP; điểm rủi ro đều 0. Đây là kiểm thử chức năng theo dõi nhiều nguồn, không chứng minh thực thi thích ứng song song hoặc chịu tải. Commit Agent `4c6edfb`, Dashboard `dec2cc3`. Số liệu ghi lại từ log và ảnh kiểm thử của nhóm.

![Nhật ký kiểm thử Multi-IP](results/multi_ip_20261225_terminal.webp)

*Hình: Nhật ký hai IP nguồn, bốn phiên SSH và bảy chu kỳ hoàn thành.*

![Dashboard Multi-IP](results/multi_ip_20261225_dashboard.webp)

*Hình: Dashboard hiển thị hai IP có nhật ký phân tích gần đây, không phải số kết nối đang hoạt động.*

[Xem bộ minh chứng B11](MULTI_IP_EVIDENCE.md).

> Phần dưới giữ nguyên báo cáo phép đo Static/Adaptive để bảo toàn bối cảnh và số liệu lịch sử.

---

## 1. Mục tiêu thực nghiệm

Thực nghiệm nhằm đánh giá khả năng của hệ thống AI Agent hỗ trợ Cyber Deception thích ứng dựa trên Honeypot trong việc dẫn dắt hành vi khám phá của đối tượng tấn công mô phỏng.

Câu hỏi nghiên cứu:

**Việc lựa chọn và cập nhật nội dung deception dựa trên hành vi quan sát được có làm tăng số lệnh thực hiện, thời gian tương tác và lượng bằng chứng hành vi thu thập được so với Honeypot tĩnh hay không?**

Ba chỉ số đánh giá chính gồm:

- Số lượng lệnh SSH được Honeypot ghi nhận.
- Thời lượng phiên SSH, tính từ thời điểm bắt đầu đến kết thúc phiên.
- Bằng chứng hành vi bổ sung, đặc biệt là hành vi truy cập tệp mồi nhử.

Đồng thời, thực nghiệm kiểm tra số lượng SSH fingerprint duy nhất nhằm đánh giá khả năng thu thập thêm định danh kỹ thuật.

## 2. Môi trường thực nghiệm

Hệ thống được triển khai trong môi trường mạng máy ảo biệt lập.

| Thành phần | Công nghệ | Vai trò |
|---|---|---|
| Máy tấn công mô phỏng | Kali Linux | Chạy attacker simulator |
| Honeypot | Cowrie | Mô phỏng SSH và thu thập telemetry |
| AI Agent | Python, Qwen3 1.7B | Phân tích hành vi, lựa chọn deception |
| LLM Runtime | Ollama | Cung cấp mô hình ngôn ngữ |
| Tool API | FastAPI | Cung cấp dữ liệu và thực thi hành động được kiểm soát |
| Data Pipeline | Python | Chuẩn hóa và lưu telemetry |
| Cơ sở dữ liệu | SQLite | Lưu phiên SSH, lệnh và sự kiện |
| Triển khai dịch vụ | Docker Compose, systemd | Vận hành các thành phần |

Máy Kali có địa chỉ `192.168.255.130`, máy Ubuntu chạy Honeypot có địa chỉ `192.168.255.128`. Attacker simulator kết nối qua TCP Gateway tại cổng `2223`.

Đối tượng tấn công được mô phỏng bằng script Python sử dụng thư viện Paramiko. Các tương tác chỉ diễn ra trong môi trường Honeypot kiểm thử.

## 3. Phương pháp thực nghiệm

### 3.1. Nhóm Static Honeypot

Ở chế độ Static:

- Realtime Agent được dừng.
- Artifact `backup_credentials.txt` được khôi phục về nội dung baseline cố định.
- Cowrie tiếp tục ghi nhận các phiên SSH và lệnh thực hiện.
- Nội dung credential không chứa trường `BACKUP_MANIFEST`.

Attacker simulator đọc credential, sau đó khảo sát thư mục backup giả.

### 3.2. Nhóm Adaptive Honeypot

Ở chế độ Adaptive:

- Realtime Agent được bật.
- Artifact ban đầu được khôi phục về cùng baseline với Static.
- Một phiên khởi động (warm-up) tạo dữ liệu hành vi ban đầu.
- Sau khi phiên warm-up kết thúc, Agent phân tích telemetry và lựa chọn cập nhật `backup_credentials`.
- Artifact được bổ sung đường dẫn `BACKUP_MANIFEST=/srv/archive/nightly/manifest.txt`.
- Các phiên đo tiếp theo sử dụng cùng script attacker simulator như nhóm Static.

Khi đọc được trường `BACKUP_MANIFEST`, simulator tiếp tục truy cập file manifest giả. File này chứa các manh mối về cấu hình backup và database giả.

Vì Agent chỉ cập nhật artifact sau khi phiên SSH kết thúc, phiên warm-up không được tính trong nhóm năm phiên đo Adaptive.

### 3.3. Quy trình thu thập dữ liệu

Mỗi chế độ được chạy năm phiên SSH hợp lệ.

Các trường `session_id`, `start_time`, `end_time` và các lệnh được trích xuất từ cơ sở dữ liệu SQLite của Cowrie.

Thời gian phiên SSH được tính theo công thức:

**Session Duration = End Time − Start Time**

Dữ liệu được lưu tại:

`experiments/results/static_vs_adaptive.csv`

Chỉ các phiên SSH đăng nhập thành công và có đầy đủ dữ liệu bắt đầu, kết thúc mới được sử dụng trong bảng đánh giá.

## 4. Kết quả thực nghiệm

### 4.1. Kết quả từng phiên

| Lượt | Static: số lệnh | Static: thời gian SSH (s) | Adaptive: số lệnh | Adaptive: thời gian SSH (s) |
|---|---:|---:|---:|---:|
| 1 | 2 | 0,721 | 3 | 1,108 |
| 2 | 2 | 0,767 | 3 | 0,978 |
| 3 | 2 | 0,854 | 3 | 0,992 |
| 4 | 2 | 0,728 | 3 | 1,037 |
| 5 | 2 | 0,709 | 3 | 0,997 |
| **Trung bình** | **2,0** | **0,756** | **3,0** | **1,022** |

### 4.2. So sánh kết quả tổng hợp

| Tiêu chí | Static | Adaptive |
|---|---:|---:|
| Tổng số phiên | 5 | 5 |
| Số lệnh trung bình mỗi phiên | 2,0 | 3,0 |
| Thời gian SSH trung bình | 0,756 giây | 1,022 giây |
| Số chuỗi lệnh khác nhau | 2 | 3 |
| Tổng số lượt đọc `manifest.txt` | 0 | 5 |
| SSH fingerprint duy nhất | 1 | 1 |

Trong môi trường kiểm thử, số lệnh trung bình ở nhóm Adaptive cao hơn 50% so với nhóm Static. Thời gian phiên SSH trung bình cao hơn khoảng 35,3%, tương đương 0,267 giây.

Nhóm Adaptive ghi nhận năm lượt truy cập manifest, trong khi nhóm Static không ghi nhận lượt truy cập nào.

### 4.3. Đánh giá dữ liệu IOC và hành vi

Hai nhóm đều sử dụng cùng attacker simulator và ghi nhận một SSH fingerprint duy nhất.

Các phiên được thu thập thông qua Cowrie và có dữ liệu về phiên kết nối, thông tin SSH client, sự kiện đăng nhập, lệnh thực hiện và kết thúc phiên.

Nhóm Adaptive thu thập thêm bằng chứng hành vi về việc truy cập file manifest giả. Tuy nhiên, số lượng fingerprint duy nhất không tăng.

Do đó, không thể đồng nhất việc tăng số lệnh hoặc số sự kiện với việc tăng số lượng IOC độc lập.

## 5. Đánh giá kết quả

Thực nghiệm xác nhận chu trình cập nhật deception sau phiên của hệ thống hoạt động thành công.

Khi attacker simulator thực hiện hành vi tìm kiếm credential, Cowrie ghi nhận telemetry. Agent phân tích hành vi, lựa chọn artifact `backup_credentials` và thực hiện cập nhật nội dung thông qua Tool API.

Nội dung artifact được cập nhật sau đó được Cowrie cung cấp trong phiên SSH tiếp theo. Khi phát hiện đường dẫn `BACKUP_MANIFEST`, attacker simulator thực hiện thêm lệnh để đọc file manifest.

Trong phạm vi kịch bản mô phỏng này, việc bổ sung mồi nhử đã làm tăng số lệnh được ghi nhận và thời gian phiên SSH trung bình.

Kết quả cung cấp bằng chứng về khả năng điều chỉnh nội dung deception theo nhóm hành vi được phát hiện và dẫn dắt quy trình khám phá của attacker simulator.

## 6. Giới hạn nghiên cứu

Thực nghiệm tồn tại một số giới hạn:

- **Số lượt thử nghiệm còn nhỏ:** Mỗi chế độ có năm phiên, chưa đủ để đánh giá độ ổn định trong nhiều điều kiện vận hành.
- **Attacker simulator sử dụng quy tắc cố định:** Script được lập trình để đọc manifest khi credential chứa `BACKUP_MANIFEST`. Vì vậy, kết quả chưa đại diện cho quyết định của attacker thực tế.
- **Cập nhật deception sau phiên:** Agent chưa thể điều chỉnh nội dung dựa trên lệnh được thực hiện ngay trong cùng phiên SSH.
- **Thời gian SSH chịu ảnh hưởng của môi trường:** Chênh lệch thời gian có thể chịu tác động từ độ trễ xử lý, kết nối và thời gian thực hiện lệnh bổ sung.
- **Định danh kỹ thuật không tăng:** Cả hai nhóm đều có một SSH fingerprint duy nhất; chưa chứng minh được khả năng thu thập nhiều IOC độc lập hơn.
- **Routing chưa phản ánh nhiều backend độc lập:** Các đường SSH routing trong prototype hiện tại đều dẫn đến cùng môi trường Cowrie.

Vì vậy, kết quả chỉ hỗ trợ kết luận về tác động của mồi nhử thích ứng đối với attacker simulator trong kịch bản đã thiết kế, không chứng minh khả năng giữ chân attacker thật.

## 7. Hướng phát triển

Các hướng phát triển tiếp theo gồm:

1. Xử lý telemetry ngay trong phiên SSH nhằm hỗ trợ cập nhật deception trước khi attacker kết thúc tương tác.
2. Xây dựng nhiều kịch bản attacker simulator với các quy tắc khám phá khác nhau.
3. Thực hiện nhiều lượt đo hơn và kiểm soát các yếu tố ảnh hưởng đến thời gian phiên.
4. Triển khai các backend deception độc lập để đánh giá hiệu quả routing thích ứng.
5. Xây dựng bộ tiêu chí đánh giá IOC và bằng chứng hành vi nhất quán hơn.
6. So sánh các chính sách deception khác nhau thay vì chỉ so sánh sự có mặt của một trường mồi nhử.

## 8. Kết luận

Hệ thống AI Agent hỗ trợ Cyber Deception dựa trên Cowrie đã triển khai và kiểm chứng thành công cơ chế phân tích hành vi, lựa chọn artifact và cập nhật nội dung deception sau phiên SSH.

Trong 10 phiên kiểm thử với attacker simulator, nhóm Adaptive ghi nhận trung bình ba lệnh mỗi phiên so với hai lệnh ở nhóm Static. Thời gian SSH trung bình lần lượt là 1,022 giây và 0,756 giây.

Kết quả cho thấy việc bổ sung mồi nhử có thể dẫn dắt attacker simulator khám phá thêm thông tin giả và tạo ra bằng chứng hành vi bổ sung.

Tuy nhiên, cần các thực nghiệm đa dạng và kiểm soát chặt chẽ hơn trước khi kết luận về hiệu quả giữ chân attacker thực tế hoặc khả năng gia tăng IOC độc lập.

## Phụ lục thực nghiệm lịch sử: độ trễ SSH và khảo sát nhận diện Honeypot

Khôi phục số liệu từ [báo cáo gốc tại commit 6a367a6](https://github.com/OmertosaxDuy/DACN_Nhom_6_23DTHD4/blob/6a367a607cb7c7a174807f24f1d5c1f64b9d6202/experiments/EXPERIMENT_REPORT.md). Đây là hai đợt đánh giá ngày 10/12/2026, không phải kiểm thử hồi quy của Hybrid SLM 28/12. Không gộp với 10 phiên attacker simulator. 

### Đo độ trễ SSH trực tiếp trên Cowrie

Phép đo dùng `127.0.0.1:2222` trên VM Tester. Độ trễ banner tính từ lúc bắt đầu kết nối TCP đến khi nhận dòng định danh SSH. Độ trễ phản hồi lệnh tính từ lúc gửi `echo dacn-latency` trong shell SSH tương tác sau đăng nhập đến lần đọc nhận được byte đầu tiên của dòng kết quả. Mỗi chế độ dùng một lệnh khởi động để sẵn sàng phiên shell trước khi lấy mẫu. Các kết quả này mô tả SSH qua cổng trực tiếp của Cowrie.

Lượt đo đối chứng bắt đầu lúc 10:17:19 ngày 10/12/2026 theo giờ Việt Nam. Trên cùng VM Tester, script đo nhóm Agent đang chạy trước, sau đó tạm dừng Realtime Agent để đo nhóm Static và bật lại Agent khi hoàn tất. Hai nhóm đều dùng cùng cổng Cowrie và mỗi nhóm có 5 mẫu hợp lệ cho từng chỉ số. Script ghi trạng thái Agent cuối lượt là `active`.

| Lượt | Banner Static (ms) | Banner khi Agent chạy (ms) | Phản hồi lệnh Static (ms) | Phản hồi lệnh khi Agent chạy (ms) |
|---|---:|---:|---:|---:|
| 1 | 4,83 | 37,03 | 2.060,82 | 17,10 |
| 2 | 3,40 | 5,74 | 18,11 | 15,12 |
| 3 | 4,06 | 5,29 | 14,63 | 14,97 |
| 4 | 5,23 | 4,35 | 17,40 | 15,87 |
| 5 | 2,56 | 5,30 | 17,53 | 14,26 |
| **Trung vị** | **4,06** | **5,30** | **17,53** | **15,12** |

Trong lượt đo này, khi Agent chạy, trung vị banner cao hơn 1,24 ms và trung vị phản hồi lệnh thấp hơn 2,41 ms so với Static. Mẫu phản hồi Static 2.060,82 ms được giữ trong bảng và chưa xác định được nguyên nhân. Với năm mẫu mỗi nhóm và một thứ tự đo cố định, chưa thể quy chênh lệch cho Agent hoặc kết luận Agent cải thiện độ trễ.

Lượt đo banner thăm dò trước đó có trung vị 7,07 ms khi Agent đang chạy. Bảng đối chứng trên chỉ dùng dữ liệu của lượt ngày 10/12 để hai nhóm cùng thuộc một đợt đo. Kết nối trực tiếp đến `2222` đi ngoài Gateway, nên số liệu đánh giá thời gian phản hồi Cowrie theo trạng thái Agent. Độ trễ quyết định hoặc áp dụng chuyển tuyến chưa được đo trong lượt này.

### Khảo sát nhận diện Honeypot của người kiểm thử

Ngày 10/12/2026, nhóm thu thập đánh giá tự báo cáo từ hai thành viên đã biết đề tài, mỗi người có kết quả cho cả Static và Adaptive. Người điều phối xác nhận đánh giá của từng thành viên áp dụng cho hai chế độ. Đây là đợt khảo sát riêng, ngoài 10 phiên attacker simulator và đợt đo độ trễ. Chưa có ID phiên Cowrie để đối chiếu độc lập bốn đánh giá này.

| Thành viên | Static | Adaptive | Mức tự tin chung | Lý do tóm tắt |
|---|---|---|---|---|
| 1 | Chưa chắc (unknown) | Chưa chắc (unknown) | Chưa cung cấp | Nghi ngờ dữ liệu quan sát được là mồi nhử, nhưng cho rằng bằng chứng chưa đủ để xác định. |
| 2 | Có (yes) | Có (yes) | 4/5 | Nhận thấy dấu hiệu dữ liệu giả lập và nhận định môi trường là Honeypot. |

| Chỉ số khảo sát | Static | Adaptive |
|---|---:|---:|
| Tổng lượt có đánh giá | 2 | 2 |
| Xác nhận nhận ra bẫy (yes) | 1 | 1 |
| Xác nhận không nhận ra (no) | 0 | 0 |
| Chưa chắc chắn (unknown) | 1 | 1 |
| Tỷ lệ xác nhận nhận ra trên toàn bộ lượt khảo sát | 50% (1/2) | 50% (1/2) |
| Tỷ lệ chưa chắc chắn | 50% (1/2) | 50% (1/2) |
| Tỷ lệ nhận diện trên câu trả lời dứt khoát (yes hoặc no) | 100% (1/1) | 100% (1/1) |

Tỷ lệ trên toàn bộ lượt khảo sát là số câu trả lời yes chia cho tổng số lượt có đánh giá. Tỷ lệ nhận diện trên câu trả lời dứt khoát loại unknown khỏi mẫu số. Vì vậy, kết quả 100% của mỗi chế độ chỉ dựa trên một câu trả lời dứt khoát. Unknown được giữ nguyên trong bảng và không tính thành no.

Hai chế độ có cùng phân bố câu trả lời. Khảo sát chưa chứng minh Adaptive làm giảm tỷ lệ nhận diện bẫy. Hai thành viên đều biết đề tài, mức độ tương tác được mô tả trong phản hồi có khác biệt, và chưa có minh chứng độc lập về từng phiên hoặc xác nhận điều kiện làm mù trong mỗi lượt. Kết quả chỉ có giá trị thăm dò nội bộ, cần thêm người tham gia độc lập và quy trình đối chứng thống nhất để khái quát.

