# Xây dựng AI Agent hỗ trợ Cyber Deception thích ứng dựa trên Honeypot

Đồ án dùng Cowrie để ghi nhận tương tác SSH, phân loại hành vi và điều hướng kết nối trong lab. Agent kết hợp quy tắc với Qwen3 1.7B qua Ollama. Dashboard **Mạng Mồi** hiển thị kết quả phân tích, điểm rủi ro, hành động được đề xuất và bằng chứng chuyển tuyến.

## Kiến trúc demo

| Thành phần | Vai trò |
|---|---|
| SSH Gateway · 2223 | Chọn backend cho mỗi kết nối mới. Nhật ký Gateway xác nhận backend TCP đã kết nối. |
| Normal · 2224 | SSH bình thường cho IP tin cậy trong lab. |
| Decoy · 2225 | Tuyến ban đầu cho IP chưa tin cậy và chưa được ghim. |
| Cowrie · 2226 | Tuyến cho kết nối mới khi IP đã được ghim. |
| Pipeline, Tool API và Agent | Liên kết lệnh với phiên SSH, phân loại hành vi và ghi lại quyết định. |
| Tổng quan · 8501 và Điều phối IP · 8502 | Xem chu kỳ phân tích, trạng thái ghim và bằng chứng kết nối vào từng tuyến. |

Phiên SSH đang mở giữ backend của nó. Khi Agent ghim IP, Gateway áp dụng tuyến mới ở lần kết nối tiếp theo. **Tuyến Agent chọn**, **trạng thái ghim**, **kết nối TCP tại Gateway** và **phiên SSH trong Cowrie** là bốn bằng chứng cần đối chiếu. Xem [workflow](WORKFLOW.md) và [kịch bản quay demo](DEMO.md).

## Hybrid AI Agent

Quy tắc phân loại các lệnh khớp mẫu rõ ràng. Qwen phân tích những lệnh còn lại và đề xuất hành động theo bằng chứng. Chính sách xác định điểm rủi ro và bộ kiểm tra giới hạn hành động trước khi thực thi. Những hành động được hỗ trợ gồm quan sát, tăng giám sát và cập nhật tệp mồi trong lab.

Python, Cowrie, Docker Compose, FastAPI, SQLite, Streamlit và Ollama là các thành phần chính. Máy Tester chạy các dịch vụ lab, máy Windows có thể phục vụ Ollama, và máy khách SSH thực hiện phần trình diễn.

## Mở dashboard trên máy Tester

Chạy từ thư mục gốc với môi trường Python của dự án. Hai trang cần Tool API, nhật ký và cơ sở dữ liệu của lab hiện có. Máy Tester cũng cần cấu hình dịch vụ Normal, Decoy và Cowrie riêng cho ba tuyến. Docker Compose trong repo không khởi tạo sẵn SSH Normal và SSH Decoy của máy Tester.

```bash
python -m pip install -r dashboard/requirements.txt
python -m streamlit run demo_ui.py --server.address 127.0.0.1 --server.port 8501
```

Mở terminal khác, kích hoạt cùng môi trường Python và đặt mã quản trị cho trang Điều phối IP.

```bash
read -rsp 'Mã quản trị dashboard: ' DACN_PIN_ADMIN_TOKEN
printf '\n'
export DACN_PIN_ADMIN_TOKEN
python -m streamlit run routing_demo_ui.py --server.address 127.0.0.1 --server.port 8502
```

## Kiểm chứng hiện có

- Một chu kỳ phân tích ghi nhận **26 lệnh**, gồm **22 Quy tắc, 4 LLM, 0 Cache và 0 Chưa rõ**, mất **43,1 giây** ở bước phân tích.
- Gateway ghi nhận cùng một IP lab kết nối thành công vào Decoy, rồi vào Cowrie trong một kết nối mới với lý do `agent_pin`.
- Chu kỳ 26 lệnh có `observe_only` và `no_action`. Bằng chứng hiện có chưa nối chu kỳ đó với thời điểm tạo ghim và không dùng chu kỳ đó để chứng minh một hành động cập nhật mồi đã thực thi.

## Tài liệu và mã nguồn

- [Workflow trên máy Tester](WORKFLOW.md)
- [Kịch bản demo, checklist ảnh và vị trí video](DEMO.md)
- [Kiến trúc thiết kế](ARCHITECTURE.md)
- [Tool API](TOOL_API.md)
- `agent/` phân tích và đánh giá rủi ro, `gateway/` quản lý tuyến SSH, `data_pipeline/` và `tool_api/` xử lý dữ liệu, `dashboard/` và hai tệp giao diện hiển thị kết quả.

## Thành viên

- Lê Duy
- Lê Phi Hoàng
- Phạm Nhật Huy
