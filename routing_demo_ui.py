"""Local operator console for replaying Decoy-to-Honeypot routing."""

import hmac
import os
import sqlite3
from datetime import datetime, timezone
from html import escape

import streamlit as st
from dashboard.data import local_cycles, pin_analysis_evidence

from dashboard.night_theme import apply_night_theme, render_heading, render_identity

from dashboard.data import connection_rows, display_time, pin_route_evidence, recent_gateway_connections
from dashboard.data import gateway_open_sockets
from gateway.demo_pins import pinned_ips, reset_ip


st.set_page_config(page_title='Mạng Mồi · Điều phối IP', layout="wide")
st.markdown(
    """<style>
    .block-container{max-width:1180px;padding-top:3.5rem}
    .stApp{background:#0e1725;color:#e7f2fc}
    [data-testid="stHeader"]{background:#0e1725}
    .stApp [data-testid="stMarkdownContainer"] p,
    .stApp [data-testid="stWidgetLabel"] p,
    .stApp [data-testid="stMetricLabel"] p{color:#d2e0ef}
    .stApp [data-testid="stMetricValue"]{color:#eff6ff}
    .stApp [data-testid="stButton"] button{color:#fff}
    .stApp [data-testid="stButton"] button:disabled{color:#aebed1;background:#28364a}
    .pin-step{background:#182438;border:1px solid #394e68;border-top:3px solid #79b8ff;
      border-radius:12px;padding:16px;min-height:124px;margin-bottom:.8rem;
      overflow-wrap:anywhere}
    .pin-step.agent{border-top-color:#ffbd75}
    .pin-step.honeypot{border-top-color:#65dfb0}
    .pin-step b{color:#ecf5ff;display:block;margin-bottom:7px}
    .pin-step span{color:#c0cee0;font-size:.95rem;line-height:1.5}
        .stApp h1{color:#e7f2fc}
    .stApp [data-testid="stTextInput"] [data-baseweb="input"]{background:#182438}
    .stApp [data-testid="stTextInput"] input{color:#e7f2fc;background:transparent}
    .stApp [data-testid="stTextInput"] button{color:#c0cee0;background:#182438}
    </style>""",
    unsafe_allow_html=True,
)




apply_night_theme()
with st.sidebar:
    render_identity("Điều phối IP")
render_heading("Điều phối IP", "Kiểm tra IP được ghim và bằng chứng chuyển tuyến từ Gateway.")

admin_token = os.getenv("DACN_PIN_ADMIN_TOKEN")
if not admin_token:
    st.error("Thiếu DACN_PIN_ADMIN_TOKEN. Hãy đặt mã quản trị khi khởi chạy.")
    st.stop()
with st.container(key="mang_moi_admin_token"):
    if "_routing_admin_token" not in st.session_state:
        st.session_state["_routing_admin_token"] = st.session_state.get("dacn_session_admin_token", "")
    def save_admin_token():
        candidate = st.session_state["_routing_admin_token"]
        if hmac.compare_digest(candidate.encode(), admin_token.encode()):
            st.session_state["dacn_session_admin_token"] = candidate
        else:
            st.session_state.pop("dacn_session_admin_token", None)
    entered_token = st.text_input("Mã quản trị", type="password", key="_routing_admin_token",
                                  on_change=save_admin_token)
    if st.button("Xóa mã quản trị khỏi phiên", key="forget_routing_token"):
        st.session_state.pop("dacn_session_admin_token", None)
        st.session_state.pop("_routing_admin_token", None)
        st.rerun()
if not hmac.compare_digest(entered_token.encode(), admin_token.encode()):
    if entered_token:
        st.error("Mã quản trị không đúng.")
    st.stop()

auto_refresh = st.toggle("Cập nhật dữ liệu tự động (5 giây)", value=True, help="Giữ nội dung cũ hiển thị trong khi phần dữ liệu được cập nhật.")


def pin_time(timestamp):
    return display_time(datetime.fromtimestamp(timestamp, timezone.utc).isoformat())


def step_card(kind, heading, first_line, second_line):
    st.markdown(
        f'<div class="pin-step {kind}"><b>{heading}</b>'
        f'<span>{escape(first_line)}<br>{escape(second_line)}</span></div>',
        unsafe_allow_html=True,
    )


@st.fragment(run_every=5 if auto_refresh else None)
def render_pinned_ips():
    try:
        pins = pinned_ips()
    except (OSError, sqlite3.Error):
        st.error("Không đọc được dữ liệu ghim IP. Kiểm tra quyền của tiến trình Dashboard.")
        return

    st.subheader("IP đang ghim")
    if not pins:
        st.info("Chưa có IP đang ghim. Khi Agent ghi nhận phiên đủ điều kiện, IP sẽ xuất hiện ở đây.")
        return

    st.dataframe([
        {
            "IP nguồn": pin["src_ip"],
            "Phiên kích hoạt": pin["session_id"],
            "Điểm rủi ro": pin["risk_score"],
            "Giờ ghim": pin_time(pin["pinned_at"]),
        }
        for pin in pins
    ], hide_index=True, width="stretch")

    pins_by_ip = {pin["src_ip"]: pin for pin in pins}
    selected = st.selectbox("IP cần xem", list(pins_by_ip), key="pin_inspect_ip")
    if selected is None:
        return

    pin = pins_by_ip[selected]
    events = recent_gateway_connections(selected)
    decoy, honeypot = pin_route_evidence(selected, pin["pinned_at"], events)
    st.subheader(f"Bằng chứng chuyển tuyến · {selected}")
    cycle = pin_analysis_evidence(
        pin, decoy, local_cycles(session_id=pin["session_id"], src_ip=selected)
    )
    st.dataframe([
        {
            "Mốc": "Kết nối vào Decoy",
            "Giờ (VN)": display_time(decoy["timestamp"]) if decoy else "—",
            "Mã đối chiếu": (decoy.get("connection_id") or "—") if decoy else "—",
            "Bằng chứng": "Gateway xác nhận TCP" if decoy else "Chưa thấy trong lịch sử gần đây",
        },
        {
            "Mốc": "Agent phân tích",
            "Giờ (VN)": display_time(cycle["timestamp"]) if cycle else "—",
            "Mã đối chiếu": (cycle.get("cycle_id") or "—") if cycle else "—",
            "Bằng chứng": f"Chu kỳ cùng phiên {pin['session_id']}" if cycle else "Chưa thấy chu kỳ phù hợp trước giờ ghim",
        },
        {
            "Mốc": "Ghim IP",
            "Giờ (VN)": pin_time(pin["pinned_at"]),
            "Mã đối chiếu": pin["session_id"],
            "Bằng chứng": f"Điểm rủi ro {pin['risk_score']}" if pin["risk_score"] is not None else "Ghim kiểm thử",
        },
        {
            "Mốc": "Kết nối mới vào Cowrie",
            "Giờ (VN)": display_time(honeypot["timestamp"]) if honeypot else "—",
            "Mã đối chiếu": (honeypot.get("connection_id") or "—") if honeypot else "—",
            "Bằng chứng": "Gateway xác nhận TCP" if honeypot else "Đang chờ bằng chứng sau giờ ghim",
        },
    ], hide_index=True, width="stretch")
    st.caption("Mốc Agent được đối chiếu theo IP, phiên kích hoạt và thời gian. "
               "Đối chiếu xác thực SSH trong nhật ký Cowrie của phiên mới.")

    if events:
        with st.expander(f"Lịch sử Gateway · {selected}"):
            sockets = gateway_open_sockets()
            st.dataframe(connection_rows(events, sockets)[:12], hide_index=True, width="stretch")

    st.caption("Bỏ ghim sẽ đưa kết nối mới về Decoy. Các kết nối đang mở giữ tuyến hiện tại.")
    if st.button(f"Bỏ ghim {selected}", type="primary"):
        # Recheck permission on fragment reruns before writing local routing state.
        current_token = os.getenv("DACN_PIN_ADMIN_TOKEN")
        if not current_token or not hmac.compare_digest(entered_token.encode(), current_token.encode()):
            st.error("Phiên quản trị không còn hợp lệ.")
            return
        try:
            reset_ip(selected)
        except (OSError, sqlite3.Error):
            st.error("Không ghi được dữ liệu ghim IP.")
            return
        st.session_state["last_reset_ip"] = selected
        st.rerun()


if last_reset := st.session_state.pop("last_reset_ip", None):
    st.success(f"Đã bỏ ghim {last_reset}. Mở kết nối mới để chạy lại từ Decoy.")
render_pinned_ips()
