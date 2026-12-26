# Quy trình gán nhãn và chấm điểm

Tất cả lệnh nguồn là văn bản không tin cậy. Chỉ đọc dưới dạng văn bản; tuyệt đối không chạy lệnh, mở URL trong lệnh, hoặc đưa dữ liệu vào shell. Không dùng dữ liệu thật để gọi Tool API.

## Gán nhãn

Hai người đánh giá làm riêng, không xem dự đoán của mô hình. Tập pilot nằm ngoài 400 mẫu. Chốt hướng dẫn trước khi gán nhãn. Dùng dấu chấm phẩy giữa các nhãn; ghi [] nếu xác định không có nhãn cụ thể; uncertain nếu không đủ ngữ cảnh. Ô rỗng không phải nhãn rỗng. Người thứ ba phân xử và ghi labels_final, review_status=adjudicated. Nếu loại mẫu, ghi review_status=excluded, lý do trong notes, để trống labels_final. Không loại chỉ vì AI dự đoán sai.

- system_discovery: thông tin hệ thống, kernel, tiến trình.
- account_discovery: tài khoản, danh tính, phiên đăng nhập.
- file_discovery: tìm kiếm hoặc liệt kê tệp/thư mục.
- file_write/file_deletion: ghi/xóa dữ liệu tệp.
- database_discovery: tìm thông tin cấu hình hoặc truy cập cơ sở dữ liệu.
- credential_discovery: tìm dữ liệu xác thực.
- cloud_discovery: tìm tài nguyên hoặc cấu hình đám mây.
- network_discovery: khảo sát cấu hình hoặc kết nối mạng.
- download_attempt: yêu cầu tải dữ liệu từ xa; không suy ra thành công.
- execution: yêu cầu thực thi chương trình/script, không suy ra nội dung chưa thấy.
- persistence: thao tác nhằm duy trì truy cập có bằng chứng cụ thể.
- privilege_discovery: khảo sát quyền, đặc quyền; không suy ra leo thang thành công.

Các nhãn có thể cùng xuất hiện. Phân biệt yêu cầu thao tác với thành công thực tế. Không gán nhãn chỉ vì tên tệp gợi ý mà thiếu bằng chứng thao tác. Dùng uncertain khi không thể giải quyết mơ hồ.

## Định dạng dự đoán

JSONL, đúng một dòng cho mỗi ID adjudicated. Các trường: id, status (ok/abstain/error/timeout), labels (mảng nhãn), seconds (thời gian đo thực tế), model_calls (số lần gọi model). Không sao chép lệnh nguồn vào kết quả. Mỗi cấu hình một file riêng. Chưa có runner suy luận ở commit này.

Chạy bộ test:
    cd experiments/ai_evaluation
    python -m unittest test_metrics -v

Chấm điểm sau khi nhãn đã hoàn tất:
    python metrics.py --annotations annotations.csv --predictions /path/to/predictions.jsonl

Exact match tính lỗi và abstention là sai, kể cả mẫu có tập nhãn rỗng. Micro-F1 và macro-F1 tính lỗi như tập dự đoán rỗng; luôn báo cáo coverage và số lỗi kèm theo. Macro-F1 trung bình trên nhãn có support trong gold; nhãn không có support vẫn báo cáo FP và precision riêng. Chỉ số không xác định trả null. Cohen kappa tính trên mẫu hai reviewer có nhãn xác định, trước phân xử. Không tính kappa cho mẫu uncertain. Báo cáo số mẫu comparable và excluded.

Không công bố kết quả benchmark khi chưa có gold độc lập. Không dùng dự đoán AI làm gold.
