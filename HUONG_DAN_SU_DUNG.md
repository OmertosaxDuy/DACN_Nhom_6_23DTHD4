# Hướng dẫn cài đặt và sử dụng Mạng Mồi

Đồ án nhóm 06 – Adaptive Cyber Deception sử dụng AI Agent, Cowrie, Gateway SSH, Tool API và Dashboard. Hướng dẫn này dành cho thành viên và giảng viên muốn chạy thử bản demo từ một Ubuntu VM mới, trong mạng lab được phép.

## 1. Chuẩn bị

- Ubuntu có systemd, tài khoản thường có quyền sudo, Git, Python 3 với venv, Docker Engine và Docker Compose v2.
- Ollama và model `qwen3:1.7b` đã cài trên Ubuntu hoặc một máy phục vụ model thuộc lab. Có đủ RAM và dung lượng cho model, các image Docker và dữ liệu.
- Một Ubuntu VM đủ để kiểm tra toàn bộ luồng Decoy → Agent → Cowrie. Kali và SSH Normal là phần mở rộng tùy chọn.
- Các cổng 2222, 2223, 2225, 2226, 8000, 8501 và 8502 trên Ubuntu chưa bị dịch vụ khác chiếm.

Kiểm tra công cụ trên Ubuntu:

```bash
sudo apt update
sudo apt install -y git python3 python3-venv openssh-client
docker compose version
systemctl --version
```

Cài Docker Engine cùng Compose v2 nếu lệnh kiểm tra chưa chạy được. Trên máy đang chạy Ollama, tải model:

```bash
ollama pull qwen3:1.7b
ollama list
```

Ollama phải đang phục vụ API. Nếu đặt trên máy riêng, cấu hình Ollama để Ubuntu VM truy cập được trong mạng lab.

## 2. Tải đúng bản demo

Trên Ubuntu mới:

```bash
git clone --branch tester/two-ssh-routes --single-branch https://github.com/OmertosaxDuy/DACN_Nhom_6_23DTHD4.git DACN-demo
cd DACN-demo
git log -1 --oneline
bash scripts/demo_lab.sh setup
```

Script tạo môi trường Python, cài thư viện, sinh khóa API và mã quản trị cục bộ trong `.env` nếu tệp chưa tồn tại, đồng thời khởi tạo ba tệp mồi giả lập còn thiếu. Các tệp mồi đã tồn tại được giữ nguyên. Dùng một checkout mới khi đánh giá mẫu mồi mới.

### Cấu hình

Mặc định demo hoạt động trên cùng Ubuntu VM. Mở `.env` bằng `nano .env` nếu cần đổi:

| Biến | Mặc định demo | Ý nghĩa |
|---|---|---|
| OLLAMA_HOST | http://127.0.0.1:11434 | Địa chỉ API của Ollama |
| OLLAMA_MODEL | qwen3:1.7b | Model đã tải |
| DACN_AGENT_SOURCE_IP | 127.0.0.1 | IP nguồn Agent theo dõi |
| DACN_GATEWAY_HOST | 127.0.0.1 | Địa chỉ Gateway lắng nghe |
| DACN_PREAUTH_TRUSTED_IPS | trống | Danh sách IP tin cậy |
| TOOL_API_BASE_URL | http://127.0.0.1:8000 | Tool API |
| TOOL_API_KEY | sinh riêng | Khóa dùng trong Dashboard |
| DACN_PIN_ADMIN_TOKEN | sinh riêng | Mã quản trị điều phối IP |

Giữ các khóa trong máy lab. Khi đổi cấu hình, dừng và khởi động lại bằng script để tiến trình đọc lại môi trường.

## 3. Khởi động

```bash
bash scripts/demo_lab.sh start
bash scripts/demo_lab.sh status
```

Lần đầu Docker cần tải image và build hai service Python. Script kiểm tra model và Tool API trước khi khởi động Gateway và Agent realtime bằng systemd. Hai service phải báo `active`, các container Cowrie, SSH Decoy, relay, pipeline và Tool API phải chạy.

Launcher sử dụng các systemd unit tạm thời, tồn tại đến khi dừng hoặc khởi động lại VM. Sau khi reboot, chạy lại `start`. Sử dụng **một** Agent realtime. Service Docker `agent` cũ không thuộc quy trình này.

Nếu máy đang chạy một bản DACN cũ, sử dụng VM mới hoặc kiểm tra cấu hình các service hiện có trước khi chuyển phiên bản. Launcher từ chối ghi đè unit systemd của cài đặt khác.

## 4. Mở Dashboard

Mở terminal thứ hai tại thư mục DACN-demo:

```bash
bash scripts/demo_lab.sh dashboard
```

Truy cập http://127.0.0.1:8501 trên Ubuntu. Lấy giá trị TOOL_API_KEY từ `.env` trên máy mình và nhập ở sidebar. Bật tự cập nhật và theo phiên mới nhất.

### Chọn đúng IP nguồn cần điều tra trên Dashboard

**Bước này cần thực hiện theo môi trường demo của từng người.** Dashboard hiện có ô nhập IP nguồn với giá trị ban đầu `192.168.255.130` từ lab trước đây. Giá trị này cần được chỉnh khi môi trường thay đổi.

| Môi trường | IP nguồn cần điều tra | DACN_AGENT_SOURCE_IP |
|---|---|---|
| SSH trực tiếp từ Ubuntu vào Gateway cùng máy qua 127.0.0.1 | 127.0.0.1 | 127.0.0.1 |
| Kali kết nối sang Ubuntu trong mạng lab | IP thực tế của Kali, ví dụ 192.168.255.130 | Cùng IP Kali |

IP nguồn là địa chỉ của máy tạo kết nối mà Gateway ghi nhận. Địa chỉ backend 127.0.0.1:2225 hoặc 127.0.0.1:2226 trong cột Đích là địa chỉ dịch vụ nội bộ trên Ubuntu. Chỉ dùng 127.0.0.1 làm IP điều tra khi chính IP nguồn là 127.0.0.1.

1. Mở **Lịch sử Gateway**, kiểm tra cột **IP nguồn** của kết nối demo vừa tạo.
2. Nhập địa chỉ đó vào ô **IP nguồn cần điều tra** và nhấn **Làm mới**.
3. Kiểm tra Agent đang theo dõi cùng IP. Tại thư mục dự án, chạy:

```bash
grep '^DACN_AGENT_SOURCE_IP=' .env
sudo journalctl -u cyber-realtime-agent.service -b --no-pager | grep -F 'Attacker identity:' | tail -n 1
```

Nếu Agent theo dõi IP khác, điều chỉnh `DACN_AGENT_SOURCE_IP` trong `.env` rồi dừng và chạy lại launcher như mục 3 và 8. Khi kết nối từ Kali, cũng cần cấu hình `DACN_GATEWAY_HOST` theo mục 6 để Gateway nhận kết nối từ mạng lab.

**Cách đọc kết quả:** Thông báo “Chưa có phiên Cowrie cho IP này” chỉ cho biết bộ lọc IP hiện tại không trả về phiên. Hãy kiểm tra IP nguồn trước khi kết luận hệ thống lỗi. Để xác nhận demo 3B thành công, đối chiếu phiên SSH, telemetry, quyết định và kết quả thực thi của Agent. Để xác nhận chuyển tuyến sang Cowrie, kiểm tra một kết nối SSH mới vào backend 2226 sau khi Agent ghim IP.

Trang điều phối IP tùy chọn, chạy ở terminal riêng:

```bash
bash scripts/demo_lab.sh routing
````

Mở http://127.0.0.1:8502 và nhập DACN_PIN_ADMIN_TOKEN trong `.env`. Trang này dùng cho quản trị lab. Ghim IP bằng tay là thao tác quản trị, còn bằng chứng tự động cần có log Agent và Gateway.

## 5. Thực hiện một phiên demo thật

Trong terminal Ubuntu thứ ba, thiết lập xác minh host key của cả hai backend bằng public key lấy trực tiếp từ container trong lab. Gateway có thể đổi backend qua các phiên nên cả hai khóa được lưu dưới cùng một alias.

```bash
cd DACN-demo
key_dir=$(mktemp -d)
sudo docker compose cp ssh-decoy:/cowrie/cowrie-git/var/lib/cowrie/ssh_host_ed25519_key.pub "$key_dir/decoy.pub" &&
sudo docker compose cp cowrie:/cowrie/cowrie-git/var/lib/cowrie/ssh_host_ed25519_key.pub "$key_dir/cowrie.pub" &&
ssh-keygen -lf "$key_dir/decoy.pub" &&
ssh-keygen -lf "$key_dir/cowrie.pub" &&
awk '$1 == "ssh-ed25519" {print "dacn-demo-local", $1, $2}' "$key_dir/decoy.pub" "$key_dir/cowrie.pub" > "$key_dir/known_hosts"
```

Nếu public key chưa tồn tại, kiểm tra container đã sẵn sàng và thử lại. Chỉ tiếp tục khi hai lệnh xác minh fingerprint thành công.

```bash
ssh -p 2223 -o HostKeyAlias=dacn-demo-local \
  -o UserKnownHostsFile="$key_dir/known_hosts" \
  -o GlobalKnownHostsFile=/dev/null \
  -o StrictHostKeyChecking=yes -o HostKeyAlgorithms=ssh-ed25519 \
  -o PreferredAuthentications=password -o PubkeyAuthentication=no \
  root@127.0.0.1
```

Dùng tài khoản giả lập root và mật khẩu lab đã định trong `cowrie/ssh-decoy-userdb.txt` hoặc `cowrie/etc/userdb.txt` của chính checkout. Mật khẩu SSH lab độc lập với mật khẩu sudo Ubuntu. Không dùng mật khẩu thật của người dùng làm dữ liệu mồi.

Trong shell mô phỏng, nhập từng lệnh quan sát sau:

```text
whoami
pwd
ls /root
cat /root/db_config.txt
cat /root/cloud_keys.txt
cat /root/backup_credentials.txt
```

Các tệp chứa dữ liệu giả lập chỉ trong lab. Giữ kết nối trong lúc Agent xử lý; mỗi lần gọi model có thể mất vài giây hoặc lâu hơn tùy thiết bị. Có thể đóng phiên bằng `exit`.

Trong Dashboard, kiểm tra theo trình tự:

1. **Gateway** – phiên mới qua 2223 được đưa tới Decoy 2225 khi IP chưa tin cậy và chưa được ghim.
2. **Lệnh & telemetry** – đối chiếu ID phiên, thời gian và lệnh thực tế.
3. **Phân tích Agent** – xem hành vi, điểm rủi ro, nguồn phân loại, đề xuất của Qwen, công cụ được chọn (nếu có), kết quả kiểm tra và quyết định.
4. **Deception timeline** – xem từng tệp được cập nhật và nội dung trước/sau khi có sự kiện thành công. Mô hình có thể chọn một hoặc nhiều tệp hợp lệ, hoặc chỉ quan sát. Cùng bằng chứng đã áp dụng có thể không tạo thay đổi mới.
5. **Điều phối IP** – nếu Agent đủ điều kiện ghim IP, mở một kết nối SSH mới bằng cùng lệnh trên. Kiểm tra Gateway có sự kiện `route_to_honeypot`, lý do `agent_pin` và backend 2226. Tuyến của phiên TCP đã mở không tự đổi.

Theo dõi log từ terminal Ubuntu:

```bash
sudo journalctl -u cyber-realtime-agent.service -f
```

Ở terminal khác:

```bash
sudo journalctl -u cyber-gateway.service -f
```

Dùng Ctrl+C để thoát theo dõi log. Giá trị mồi sinh ngẫu nhiên, dùng tên miền .invalid và thông tin giả lập. Chỉ số nhận diện bẫy của mẫu mới cần khảo sát lại nếu muốn khẳng định hiệu quả giảm nhận diện.

## 6. Mở rộng sang hai máy Ubuntu và Kali

Trên Ubuntu đổi `DACN_GATEWAY_HOST` sang IP riêng của Ubuntu trong mạng lab, `DACN_AGENT_SOURCE_IP` sang IP riêng của Kali. Dừng và chạy lại script. Trên Kali, chuyển hai **public key** đã xác minh ở bước 5 qua kênh quản trị lab và lập một known_hosts riêng tương ứng. Sau đó kết nối đến IP Ubuntu cổng 2223 bằng SSH với kiểm tra host key nghiêm ngặt, dùng IP nguồn đã cấu hình. Dashboard vẫn chạy trên Ubuntu và chọn đúng IP Kali.

Kịch bản Normal (3A) cần có SSH server lab riêng ở 127.0.0.1:2224 cùng tài khoản/key được quản trị viên cấp và IP nguồn được cấu hình trong DACN_PREAUTH_TRUSTED_IPS. Launcher cơ bản không dựng Normal SSH server. Kịch bản 3B sử dụng IP chưa tin cậy, Decoy và Cowrie. Xem thêm [kịch bản demo](DEMO.md).

| Cổng | Vai trò |
|---|---|
| 2223 | Gateway SSH |
| 2224 | Normal SSH tùy chọn |
| 2225 | SSH Decoy |
| 2226 | Cowrie sau chuyển tuyến |
| 2222 | Cowrie trực tiếp trong Ubuntu |
| 8000 | Tool API cục bộ |
| 8501, 8502 | Dashboard và trang điều phối IP |

Giữ backend và Dashboard trên loopback, chỉ mở Gateway trên mạng lab khi cần kết nối từ Kali.

## 7. Xử lý sự cố

| Hiện tượng | Kiểm tra |
|---|---|
| Tool API không sẵn sàng | `sudo docker compose logs --tail=60 tool-api data-pipeline`, kiểm tra khóa API và cổng 8000 |
| Gateway active nhưng SSH lỗi | `sudo docker compose ps`, log Cowrie/Decoy/relay và Gateway |
| SSH báo host key thay đổi | Xuất lại public key từ backend được quản trị, đối chiếu fingerprint rồi tạo known_hosts riêng như bước 5 |
| Gateway có kết nối nhưng Dashboard báo chưa có phiên | Đối chiếu cột IP nguồn, ô IP cần điều tra và DACN_AGENT_SOURCE_IP theo mục 4 |
| Có kết nối nhưng không có lệnh | Kiểm tra đã đăng nhập thành công, đúng IP và log pipeline |
| Có lệnh nhưng Agent chưa phân tích | Kiểm tra nguồn IP, Ollama, journal Agent và trạng thái đang xử lý |
| Có quyết định nhưng timeline trống | Kiểm tra trạng thái execution và log Tool API. Một quyết định observe_only không có cập nhật tệp |
| Dashboard cũ hoặc dịch vụ trỏ nhầm checkout | Kiểm tra nhánh Git, WorkingDirectory của systemd và đường dẫn Docker mount |

```bash
git status -sb
systemctl show cyber-realtime-agent.service cyber-gateway.service -p WorkingDirectory -p ExecStart
sudo docker compose logs --tail=40 ssh-decoy cowrie data-pipeline tool-api
bash scripts/demo_lab.sh status
```

## 8. Dừng demo và cập nhật

Dừng hai Dashboard bằng Ctrl+C trong terminal tương ứng. Sau đó:

```bash
bash scripts/demo_lab.sh stop
```

Dữ liệu SQLite, log Cowrie và tệp mồi vẫn được giữ lại. Khi cập nhật code, dừng demo trước, kiểm tra Git sạch rồi chạy:

```bash
git pull --ff-only origin tester/two-ssh-routes
bash scripts/demo_lab.sh setup
bash scripts/demo_lab.sh start
```

## 9. Tài liệu, kiểm thử và tiêu chí chốt phiên bản

- [README – tổng quan và liên kết minh chứng](README.md)
- [DEMO – kịch bản và hình ảnh](DEMO.md)
- [Video demo](https://youtu.be/zk3xCTRDRx8)
- [Báo cáo thực nghiệm Static và Adaptive](experiments/EXPERIMENT_REPORT.md)
- [WORKFLOW – luồng Agent và Tool API](WORKFLOW.md)

Kiểm thử nhanh logic tạo tệp mồi, lựa chọn công cụ và Dashboard sau setup:

```bash
.venv/bin/python -m unittest agent.test_artifact_content agent.test_model_response dashboard.test_dashboard
```

Tiêu chí nghiệm thu trên VM mới: cài thành công, cả hai service active, Dashboard nhận phiên/lệnh, Qwen phản hồi, ít nhất một cập nhật hợp lệ được API ghi và Dashboard hiển thị trước/sau, sau đó xác minh route 2226 nếu Agent ghim IP. Kết quả từ video và thực nghiệm trước đó là minh chứng của các lần chạy đã ghi nhận. Quy trình launcher mới cần được chạy nghiệm thu trên một Ubuntu VM sạch trước khi phát hành bản ổn định.
