# Đánh giá nguồn dữ liệu và bộ mẫu AI Agent

**Trạng thái:** Đã kiểm định cấu trúc và chọn 400 mẫu thực tế có tham chiếu nguồn; chưa gán nhãn độc lập; chưa đo chất lượng AI.

## Nguồn và khả năng tái lập

Wang, Z. và cộng sự (2025), *Unveiling Evolving Threats: A Data Analysis for Next-Generation Honeypot Development*, IEEE SRDS 2025. [Bài báo](https://ieeexplore.ieee.org/document/11360425/) · [Dataset tại commit cố định](https://github.com/zyw-286/shell-attack-evolution-dataset/tree/d5f7fe120ebd921e04026b6348c3ec5d399c5df6/dataset). Dataset CC BY 4.0 theo dataset card. Bản ghi trong config commands là lệnh duy nhất theo từng giai đoạn, không phải phiên độc lập, không phải nhãn chuẩn hành vi từng lệnh. Tập session của nguồn có chuỗi ATT&CK theo IP; không gán trực tiếp cho từng lệnh. Không dùng severity Vi làm nhãn hành vi.

## Kết quả kiểm định thực tế

| Chỉ số | 2021–2022 | 2024 |
|---|---:|---:|
| Bản ghi | 12923 | 4236 |
| Hợp lệ theo schema | 12923 | 4236 |
| Tổng frequency | 65317 | 33259 |
| is_complex=true | 11939 | 3491 |
| is_complex=false | 984 | 745 |
| Trùng với giai đoạn trước | 0 | 58 |

Tổng 17159 bản ghi, 17101 lệnh khác nhau, 98576 lượt theo frequency (không phải 98576 mẫu độc lập). Completeness của các trường bắt buộc = 17159/17159 = 100%; tỷ lệ duy nhất toàn bộ = 17101/17159 = 99.6620%. command_pattern được phép null; có một lệnh complex thiếu pattern. Không đánh giá độ chính xác ngữ nghĩa bằng kiểm tra schema.

## Thuật toán chọn mẫu

1. Đọc hai tệp JSONL tại commit cố định; kiểm tra loại và giá trị bắt buộc.
2. Loại trùng chính xác theo chuỗi command; giữ tất cả tham chiếu nguồn; nếu trùng giữa hai thời kỳ, gán vào thời kỳ xuất hiện đầu tiên. Không chuẩn hóa mất ý nghĩa shell.
3. Phân tầng theo giai đoạn và cờ is_complex do tác giả cung cấp.
4. Phân bổ n=400 theo N_h/N, làm tròn xuống rồi phân bổ phần dư lớn nhất (thứ tự tên nhóm khi bằng nhau).
5. Xáo trộn Fisher–Yates bằng LCG 32-bit seed 26122026, lấy n_h bản ghi đầu mỗi tầng. Seed được cố định trước khi gán nhãn và chạy AI; chỉ nhằm tái lập, không phải thuật toán mật mã.
6. Lưu ID mẫu, vị trí dòng 1-based và Git blob SHA; không sao chép payload thực tế vào repository nhóm. Người gán nhãn truy xuất nguồn đã ghim bằng tham chiếu, chỉ đọc văn bản, không chạy lệnh hoặc tải URL nằm trong dữ liệu.

| Tầng | Tổng thể sau loại trùng | Mẫu | Tỷ lệ tổng thể | Tỷ lệ mẫu |
|---|---:|---:|---:|---:|
| 2021_2022/complex | 11939 | 279 | 69.815% | 69.750% |
| 2021_2022/simple | 984 | 23 | 5.754% | 5.750% |
| 2024/complex | 3471 | 81 | 20.297% | 20.250% |
| 2024/simple | 707 | 17 | 4.134% | 4.250% |

Chênh lệch tỷ lệ mỗi tầng dưới 1/400 = 0,25 điểm phần trăm. Bộ mẫu có 400 chuỗi lệnh khác nhau theo đối chiếu nguồn. Điều này chứng minh quy trình giữ gần đúng phân bố **giai đoạn và độ phức tạp** trong tổng thể lệnh duy nhất, không chứng minh cân bằng nhãn hoặc đại diện mọi hành vi thực tế. Lệnh tương tự và quan hệ theo phiên chưa được loại bỏ. Không dùng cỡ mẫu 400 để khẳng định khoảng tin cậy cho toàn bộ lưu lượng SSH: tập này lấy mẫu loại lệnh, không lấy mẫu theo lượt xuất hiện hoặc phiên.

## Gán nhãn độc lập

Hai người đọc văn bản lệnh, làm độc lập, không xem dự đoán AI. Dùng tập nhãn hiện tại: system_discovery, account_discovery, file_discovery, file_write, file_deletion, database_discovery, credential_discovery, cloud_discovery, network_discovery, download_attempt, execution, persistence, privilege_discovery; không có hành vi cụ thể biểu diễn bằng tập rỗng (quy đổi benign_or_unknown về rỗng theo quy ước đã công bố). Nhiều thao tác có thể có nhiều nhãn. Không suy ra việc thực thi thành công hoặc ý đồ chỉ từ tên tệp. Nếu không xác định được, đánh dấu uncertain, không tự ép nhãn. Dùng bộ pilot riêng để thống nhất hướng dẫn trước khi gán nhãn tập kiểm thử. Tính tỷ lệ đồng thuận exact-set và Cohen kappa từng nhãn trước khi phân xử; báo cáo các nhãn không xác định được kappa. Người thứ ba phân xử bất đồng. Báo cáo số mẫu loại do không đủ ngữ cảnh và phân bố nhãn sau phân xử.

## Chứng minh lợi ích của Hybrid (chưa chạy)

Cố định tập nhãn cuối, cùng phiên bản model/prompt/rule, cùng phần cứng và cùng mẫu cho Rule-only, LLM-only, Hybrid; không chỉnh tham số theo kết quả kiểm thử. Rule-only không khớp là abstention, báo cáo coverage và tính là không đúng khi tính exact accuracy toàn tập. LLM-only phải thực sự bỏ qua rule và bước hiệu chỉnh deterministic; Hybrid dùng đường xử lý hiện tại. Không gọi Tool API ghi tệp. Ghi lỗi/timeout vào mẫu số, không bỏ kết quả lỗi. Tính Exact Match Accuracy, Micro-F1, Macro-F1, precision/recall từng nhãn, latency và số lần gọi model thực tế. Với dữ liệu đa nhãn, exact match yêu cầu đúng toàn bộ tập nhãn. Đo chênh lệch Hybrid - Rule-only và Hybrid - LLM-only trên cùng mẫu; dùng bootstrap ghép cặp theo cụm nếu xác định được nhóm tương quan, báo cáo hạn chế nếu không. So sánh latency cùng điều kiện, không kết luận Hybrid tốt hơn nếu chưa có kết quả. Đánh giá riêng lựa chọn phản ứng thích ứng bằng tập tình huống độc lập có đáp án được chuyên gia kiểm tra. Dataset bên ngoài không chứa nhãn hành động đặc thù của Agent. Ngưỡng 40% cần thống nhất với giảng viên về chỉ số cụ thể.

## Câu đưa vào báo cáo

Nhóm lựa chọn dữ liệu lệnh Shell thu thập từ Cowrie của Wang và cộng sự (IEEE SRDS 2025) làm nguồn đánh giá bên ngoài. Qua kiểm định 17.159 bản ghi thuộc hai giai đoạn, 100% bản ghi đáp ứng cấu trúc bắt buộc; sau đối chiếu chuỗi lệnh chính xác còn 17.101 lệnh khác nhau. Nhóm xây dựng danh sách 400 mẫu bằng lấy mẫu phân tầng theo giai đoạn và độ phức tạp, giữ mã truy xuất nguồn để tái lập. Kết quả này xác nhận tính đầy đủ về cấu trúc và mức bảo toàn phân bố hai thuộc tính lấy mẫu, chưa xác nhận chất lượng nhãn hoặc độ chính xác AI. Việc gán nhãn độc lập và so sánh Rule-only, LLM-only, Hybrid là bước thực nghiệm tiếp theo.

## Tệp đi kèm

- `audit.json`: kết quả kiểm định thật.
- `sample_manifest.jsonl`: 400 tham chiếu nguồn, không chứa nội dung payload.
- `annotations.csv`: mẫu điền nhãn, chưa có ground truth.
- `reproduce.py`: tái lập kiểm định, tải đúng hai tệp nguồn và xác minh Git blob hash. Chạy từ root: `python3 experiments/ai_evaluation/reproduce.py`. Chỉ đọc dữ liệu; không chạy shell command trong dataset.
