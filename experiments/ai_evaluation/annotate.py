"""Independent local annotation UI. Treat source commands strictly as text."""
import csv
import json
import os
import tempfile
from pathlib import Path
import streamlit as st
from benchmark import source_rows, command_at
from metrics import LABELS, read_jsonl, labels

ROOT = Path(__file__).resolve().parent

@st.cache_data(show_spinner="Đang đọc nguồn dữ liệu đã ghim và xác minh hash...")
def load_samples():
    manifest = read_jsonl(ROOT / "sample_manifest.jsonl")
    sources = source_rows()
    return [(row["id"], row["group"], command_at(row, sources)) for row in manifest]

def load_reviews(path):
    if not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Duplicate review ID")
    for row in rows:
        if row["labels"] != "uncertain":
            labels(row["labels"])
    return {r["id"]: r for r in rows}

def save_reviews(path, rows):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".review-", text=True)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=["id","labels","notes"])
            writer.writeheader()
            writer.writerows(rows[k] for k in sorted(rows))
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)

st.set_page_config(page_title="DACN · Gán nhãn độc lập", layout="wide")
st.title("Gán nhãn hành vi — DACN")
st.caption("Chỉ đọc văn bản. Không chạy lệnh, mở URL hoặc sao chép dữ liệu vào terminal.")
st.warning("Mỗi người dùng một thư mục lưu riêng. Không xem dự đoán AI hoặc nhãn của người khác trước khi hoàn tất.")
reviewer = os.environ.get("DACN_REVIEWER", "")
if reviewer not in {"reviewer1","reviewer2"}:
    st.error("Đặt DACN_REVIEWER=reviewer1 hoặc reviewer2 khi chạy.")
    st.stop()
path = Path.home() / ".dacn-annotations" / (reviewer + ".csv")
st.caption("Người đánh giá: " + reviewer)
try:
    samples = load_samples()
    reviews = load_reviews(path)
except Exception as error:
    st.error("Không tải được dữ liệu hoặc file nhãn: " + type(error).__name__)
    st.stop()
ids = {row[0] for row in samples}
if not set(reviews) <= ids:
    st.error("File nhãn có ID ngoài tập mẫu.")
    st.stop()
st.progress(len(reviews)/len(samples), text=f"Đã gán nhãn {len(reviews)}/{len(samples)}")
pending = [row for row in samples if row[0] not in reviews]
only_pending = st.checkbox("Chỉ xem mẫu chưa gán nhãn", value=True)
options = pending if only_pending else samples
if not options:
    st.success("Đã hoàn thành lượt đánh giá. Tệp CSV chỉ chứa ID, nhãn và ghi chú.")
else:
    by_id = {row[0]:row for row in options}
    sid = st.selectbox("Mã mẫu", list(by_id))
    _, group, command = by_id[sid]
    st.caption("Tầng: " + group)
    # Plain text, not HTML, Markdown, links or executable code.
    st.text(command)
    previous = reviews.get(sid,{})
    value = previous.get("labels","")
    with st.form("annotation_" + sid):
        selected = st.multiselect("Nhãn hành vi", list(LABELS),
            default=sorted(labels(value)) if value and value != "uncertain" else [])
        uncertain = st.checkbox("Không đủ ngữ cảnh (uncertain)", value=value=="uncertain")
        empty = st.checkbox("Xác nhận không có nhãn cụ thể", value=value=="[]")
        notes = st.text_area("Ghi chú ngắn, không chép payload", value=previous.get("notes",""))
        if st.form_submit_button("Lưu nhãn"):
            if sum([bool(selected), uncertain, empty]) != 1:
                st.error("Chọn nhãn hoặc xác nhận rỗng hoặc uncertain, chỉ một loại.")
            else:
                reviews[sid] = {"id":sid,"labels":"uncertain" if uncertain else
                    ";".join(sorted(selected)) if selected else "[]","notes":notes}
                save_reviews(path,reviews)
                st.rerun()
st.caption("Tệp nhãn được lưu cục bộ: " + str(path))
if path.exists():
    st.download_button("Xuất CSV nhãn của tôi", path.read_bytes(),
                       file_name=path.name, mime="text/csv")
