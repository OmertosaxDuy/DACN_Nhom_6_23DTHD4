# Dashboard hợp nhất (nhánh thử nghiệm)

Giữ nguyên hai giao diện cũ và thêm điểm vào dashboard_app.py sử dụng Streamlit navigation (Streamlit >= 1.50).

```bash
python -m streamlit run dashboard_app.py --server.address 127.0.0.1 --server.port 8501
```

Dừng dashboard cũ trên 8501 trước khi chạy. Trang Giám sát vẫn yêu cầu API key; trang Điều phối IP vẫn yêu cầu DACN_PIN_ADMIN_TOKEN trong môi trường tiến trình và quyền truy cập dữ liệu local. Không dùng token mặc định change-me; không mở giao diện quản trị ra Internet. Hai trang cũ vẫn có thể chạy riêng. Bỏ ghim chỉ ảnh hưởng kết nối tiếp theo, không di chuyển phiên đang mở.

Trạng thái: mã tích hợp thử nghiệm, cần kiểm tra giao diện và quyền quản trị trên Ubuntu trước khi thay thế dịch vụ đang chạy.
