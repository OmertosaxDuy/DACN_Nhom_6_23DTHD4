"""Honeypot monitoring dashboard. Run: python -m streamlit run demo_ui.py"""
from datetime import datetime, timezone, timedelta
from html import escape
import json
import sqlite3

import streamlit as st
from dashboard.progress import read_progress
from dashboard.data import ROUTE_LABELS, event_timestamp, observed_ip_rows

from dashboard.night_theme import apply_night_theme, render_heading, render_identity
from dashboard.data import (API, segment, valid_ip, local_cycles, recent_gateway_connections,
                            connection_rows,
                            gateway_open_sockets, gateway_route_cards,
                            service_status, display_time, history_rows, artifact_session_timeline)
from gateway.demo_pins import read_pin_state

st.set_page_config(page_title='Mạng Mồi · Tổng quan', page_icon="◈", layout="wide")
st.markdown("""<style>
:root{--ink:#e6edf7;--muted:#91a1b8;--line:#253149;--accent:#8c9dff}
.stApp{background:#0b1120;color:var(--ink);font-family:Inter,system-ui,sans-serif}
[data-testid=stSidebar]{background:#10192c;border-right:1px solid var(--line)}

[data-testid="stSidebarHeader"]{
    position:sticky;
    top:0;
    z-index:5;
    background:#10192c;
}
[data-testid="stSidebarCollapseButton"]{
    visibility:visible !important;
}
.block-container{padding-top:4.5rem;max-width:1550px}
h1,h2,h3{letter-spacing:-.035em!important;color:#ecf2ff!important}
.eyebrow{color:#a5b4fc;font-size:11px;font-weight:700;letter-spacing:.2em;margin-bottom:10px}
.hero{padding-top:32px;display:flex;justify-content:space-between;gap:24px;border-bottom:1px solid #253149;padding-bottom:25px;margin-bottom:24px}
.hero h1{font-size:35px;margin:0;padding:0;font-weight:800}.hero p{color:#91a1b8;margin:10px 0 0;font-size:14px}
.live{color:#65dfb0;background:#102b29;border:1px solid #23504b;border-radius:30px;padding:8px 13px;font-size:11px;white-space:nowrap;height:34px}
[data-testid=stMetric]{background:#131e32;border:1px solid #253149;border-radius:14px;padding:20px}
[data-testid=stMetricLabel]{color:#91a1b8!important;font-size:12px!important}
[data-testid=stMetricValue]{color:#eef3ff!important;font-size:27px!important;font-weight:700}
.summary{background:linear-gradient(110deg,#182846,#142039);border:1px solid #344766;border-radius:14px;padding:22px 25px;margin:18px 0}
.summary .label{font-size:11px;letter-spacing:.12em;color:#a7b5cf;margin-bottom:10px}
.summary .value{font-size:22px;font-weight:700;color:#edf2ff;margin-bottom:8px}
.summary .reason{color:#b3c1d9;font-size:14px;line-height:1.6}
.pill{font-size:11px;border-radius:6px;padding:4px 8px;background:#273859;color:#d0d9ff;margin-right:6px;display:inline-block}
.footnote{font-size:12px;color:#8c9db8;margin:16px 0}
[data-testid=stExpander]{background:#111c2e;border-color:#29374f!important;border-radius:12px!important}
button[data-baseweb=tab]{font-size:14px!important}
[data-testid=stCode]{border:1px solid #263750;border-radius:10px}
[data-testid="stExpander"] summary,
[data-testid="stDownloadButton"] button {
    background: #18243a !important;
    color: #e6edf7 !important;
}
[data-testid="stExpander"] summary p,
[data-testid="stDownloadButton"] button p {
    color: #e6edf7 !important;
}
[data-testid="stExpander"] summary:hover,
[data-testid="stExpander"] summary:focus-visible,
[data-testid="stDownloadButton"] button:hover,
[data-testid="stDownloadButton"] button:focus-visible {
    background: #263858 !important;
}
[data-testid="stDownloadButton"] button {
    border-color: #5b7294 !important;
}
[data-testid="stExpander"] summary:focus-visible,
[data-testid="stDownloadButton"] button:focus-visible {
    outline: 2px solid #a5b4fc;
    outline-offset: -2px;
}
.agent-command-reason {
    color: #c5d3e9;
    background: #111c2e;
    border-left: 3px solid #778ad0;
    padding: 8px 12px;
    margin-top: 8px;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
    line-height: 1.55;
}
@media(max-width:750px){.hero{display:block}.live{display:inline-block;margin-top:18px}.hero h1{font-size:27px}}
/* Dashboard readability */
[data-testid="stHeader"] { background: #0b1120; }
[data-testid="stHeader"] button,
[data-testid="stSidebarCollapseButton"],
[data-testid="stSidebarCollapsedControl"] { color: #e6edf7 !important; }

.stApp [data-testid="stMarkdownContainer"] p,
.stApp [data-testid="stMarkdownContainer"] li,
.stApp [data-testid="stText"],
.stApp [data-testid="stText"] *,
.stApp [data-testid="stWidgetLabel"] p,
.stApp [data-testid="stExpander"] summary,
.stApp [data-testid="stButton"] button p {
    color: #e6edf7 !important;
    font-size: 1.125rem !important;
    line-height: 1.55;
}

.stApp [data-testid="stCaptionContainer"],
.stApp [data-testid="stCaptionContainer"] p,
.stApp [data-testid="stMetricLabel"] p {
    color: #bbc9dd !important;
    font-size: 1rem !important;
    line-height: 1.5;
}

.stApp [data-testid="stTabs"] [role="tab"] p {
    color: #cbd8ed !important;
    font-size: 1.125rem !important;
}
.stApp [data-testid="stTabs"] [aria-selected="true"] p {
    color: #a5b4fc !important;
    font-weight: 700;
}

.stApp [data-baseweb="input"],
.stApp [data-baseweb="select"] > div,
.stApp [data-testid="stButton"] button {
    background: #18243a !important;
    border-color: #465775 !important;
    color: #e6edf7 !important;
}
.stApp [data-baseweb="input"] > div,
.stApp [data-baseweb="select"] > div > div {
    background: transparent !important;
    color: inherit !important;
}
.stApp [data-baseweb="input"] input,
.stApp [data-baseweb="select"] input,
.stApp [data-baseweb="select"] [role="combobox"] {
    color: #e6edf7 !important;
    -webkit-text-fill-color: #e6edf7;
    font-size: 1.125rem !important;
}
.stApp [data-baseweb="select"] [aria-disabled="true"],
.stApp [data-baseweb="input"] input:disabled { opacity: 1; }
.stApp [data-baseweb="input"] input:disabled {
    -webkit-text-fill-color: #bbc9dd;
}
.stApp [data-baseweb="input"] svg,
.stApp [data-baseweb="select"] svg { color: #bbc9dd; }


.route-card{padding:18px 20px;background:#131e32;border:1px solid #344766;border-top:4px solid;border-radius:14px;margin-bottom:12px;min-height:156px}
.route-card.normal{border-top-color:#65dfb0}
.route-card.decoy{border-top-color:#79b8ff}
.route-card.honeypot{border-top-color:#ffbd75}
.route-card.waiting{border-top-color:#49576e;background:#111a2a}
.route-card.waiting .route-name{color:#aebed1}
.route-card .route-name{color:#edf2ff;font-weight:750;font-size:1.35rem;margin-top:4px}
.route-card .route-label,.route-card .route-detail{color:#bbc9dd;font-size:.95rem;line-height:1.5}
.route-card .route-detail{margin-top:10px;overflow-wrap:anywhere}
.route-card .route-status{display:block;font-weight:650;font-size:1rem;margin-top:6px}
.route-card .connected{color:#81e2bf}
.route-card .failed{color:#fda4af}
.route-card .pending{color:#bbc9dd}
</style>""", unsafe_allow_html=True)

apply_night_theme()

# A browser session owns its observation boundary; automatic refresh never resets it.
if "dacn_live_started_at" not in st.session_state:
    st.session_state["dacn_live_started_at"] = datetime.now(timezone.utc).timestamp()


def restart_live_view():
    st.session_state["dacn_live_started_at"] = datetime.now(timezone.utc).timestamp()
    st.session_state["dacn_view_mode"] = "Theo dõi mới"


def sessions_in_live_window(rows, cutoff):
    if not isinstance(rows, list):
        raise ValueError("Danh sách phiên API không hợp lệ")
    return [row for row in rows if isinstance(row, dict)
            and row.get("session_id")
            and (started := event_timestamp(row.get("start_time"))) is not None
            and started >= cutoff]


with st.sidebar:
    render_identity("Tổng quan")
    st.divider()
    st.markdown("**Kết nối dữ liệu**")
    base_url = st.text_input("Tool API", value="http://127.0.0.1:8000", disabled=True,
                             help="Kết nối được thực hiện từ tiến trình dashboard trên Tester.")
    # Widget keys are page-scoped; the separate session key survives page navigation.
    if "_overview_api_key" not in st.session_state:
        st.session_state["_overview_api_key"] = st.session_state.get("dacn_session_api_key", "")
    def save_api_key():
        st.session_state["dacn_session_api_key"] = st.session_state["_overview_api_key"]
    api_key = st.text_input("Tool API key", type="password", key="_overview_api_key",
                            on_change=save_api_key,
                            help="Chỉ giữ trong phiên trình duyệt hiện tại; không lưu vào file.")
    if st.button("Xóa API key khỏi phiên", key="forget_overview_key"):
        st.session_state.pop("dacn_session_api_key", None)
        st.session_state.pop("_overview_api_key", None)
        st.rerun()
    presentation_mode = st.toggle("Chế độ trình chiếu", value=True)
    auto_refresh = st.toggle("Cập nhật dữ liệu tự động (5 giây)", value=True)
    view_mode = st.radio("Chế độ xem", ["Theo dõi mới", "Lịch sử phiên"],
                         key="dacn_view_mode")
    live_mode = view_mode == "Theo dõi mới"
    follow_latest = live_mode
    st.button("Bắt đầu lượt theo dõi mới", key="dacn_restart_live",
              on_click=restart_live_view, width="stretch")
    st.caption("Theo dõi mới chỉ hiện phiên bắt đầu từ mốc mở Dashboard hoặc bắt đầu lượt mới. Lịch sử vẫn được lưu.")

    st.button("Làm mới", width="stretch")
    st.divider()
    st.caption("NGUỒN PHÂN LOẠI")
    st.markdown("**Điều kiện nhận diện** · Đối chiếu lệnh quan sát được\n\n**SLM** · Kết quả mô hình Qwen3:1.7b\n\n**Cache** · Tái dùng phân loại đã có\n\n**Chưa rõ** · Thiếu metadata")
    st.divider()
    st.caption("Thời gian hiển thị: Việt Nam · UTC+7")

render_heading("Tổng quan hệ thống", "Theo dõi tuyến SSH, phiên Cowrie và kết quả phân tích của Agent.")

if not api_key:
    st.info("Nhập Tool API key ở thanh bên để đọc dữ liệu của hệ thống.")
    st.caption("Dashboard dùng các GET API hiện có và log chu kỳ cục bộ. Không cần chạy Agent từ giao diện.")
    st.stop()

ACTION_LABELS = {
    "update_artifact": "Cập nhật tệp mồi",
    "increase_monitoring": "Tăng mức giám sát",
    "observe_only": "Chỉ quan sát",
}
RESULT_LABELS = {
    "executed": "Đã thực thi", "no_action": "Chỉ quan sát",
    "not_executed": "Chưa thực thi", "blocked": "Bị chặn",
    "error": "Lỗi thực thi", "already_applied": "Đã xử lý trước đó",
    "partial": "Đã thực thi một phần", "unchanged": "Nội dung giữ nguyên",
}


BEHAVIOR_LABELS = {
    "database_discovery": "Dò tìm cấu hình cơ sở dữ liệu",
    "cloud_discovery": "Dò tìm thông tin cloud",
    "credential_discovery": "Dò tìm thông tin xác thực",
    "system_discovery": "Khảo sát hệ thống",
    "account_discovery": "Khảo sát tài khoản",
    "network_discovery": "Khảo sát mạng",
    "file_discovery": "Tìm kiếm tệp",
    "file_write": "Ghi tệp",
    "download_attempt": "Yêu cầu tải tệp",
    "execution": "Dấu hiệu thực thi",
    "outbound_transfer_attempt": "Yêu cầu chuyển dữ liệu ra ngoài",
}
RISK_LABELS = {"high": "Cao", "medium": "Trung bình", "low": "Thấp"}


def render_analysis_progress(src_ip, sessions):
    progress = read_progress(src_ip)
    if live_mode and progress is not None:
        visible_ids = {row.get("session_id") for row in sessions}
        if progress.get("session_id") not in visible_ids:
            progress = None
    if progress is None:
        empty = "Chờ dữ liệu" if not sessions else "Chưa có trạng thái chạy được ghi nhận"
        st.caption(f"Tiến độ Agent · {empty}")
        return
    status = progress["status"]
    started_at = event_timestamp(progress.get("started_at"))
    updated_at = event_timestamp(progress.get("updated_at"))
    now = datetime.now(timezone.utc).timestamp()
    age = max(0, int(now - started_at)) if started_at is not None else None
    session_id = progress.get("session_id") or "—"
    if status == "running":
        if updated_at is not None and now - updated_at > 600:
            st.warning(f"Agent · Chưa cập nhật trạng thái phân tích · Phiên {session_id}")
        else:
            elapsed = f" · {age} giây" if age is not None else ""
            st.info(f"Agent · Đang phân tích · Phiên {session_id}{elapsed}")
    elif status == "error":
        st.warning(f"Agent · Lượt phân tích gặp lỗi · Phiên {session_id}")
    else:
        st.caption(f"Agent · Đã phân tích · Phiên {session_id}")


def risk_score_ring(score):
    """Render a numeric risk score from the Agent's telemetry."""
    value = score if type(score) is int and 0 <= score <= 100 else None
    color = "#a5bfcc"
    if value is not None:
        if value >= 60:
            color = "#ff7d85"
        elif value >= 40:
            color = "#ffd166"
        elif value <= 20:
            color = "#65e6ae"
    display = value if value is not None else "—"
    accessible = f"Điểm rủi ro {value} trên 100" if value is not None else "Chưa có điểm rủi ro"
    return (
        f'<span role="img" aria-label="{accessible}" style="'
        f'display:inline-grid;place-items:center;box-sizing:border-box;'
        f'width:3.5rem;height:3.5rem;flex:0 0 3.5rem;border-radius:50%;'
        f'border:3px solid {color};background:#0b1d2c;color:{color};'
        f'font-size:1.25rem;font-weight:750;line-height:1;font-variant-numeric:tabular-nums">'
        f'{display}</span>'
    )


def render_decision_summary(cycle, verified_artifact_ids):
    decision = cycle.get("decision") or {}
    execution = cycle.get("execution") or {}
    risk = RISK_LABELS.get(decision.get("risk_level"), "—")
    score = decision.get("risk_score")
    proposal = ACTION_LABELS.get(decision.get("recommended_action"), "Chưa có đề xuất")
    route = ROUTE_LABELS.get(decision.get("route"), "Chưa ghi nhận")
    status = RESULT_LABELS.get(execution.get("status"), "Chưa ghi nhận")
    if quiet_artifact_result(execution, verified_artifact_ids):
        status = "Chưa có bản ghi đổi nội dung mồi"
    evidence = list(dict.fromkeys(
        BEHAVIOR_LABELS.get(label, label) for label in (decision.get("evidence") or [])
        if isinstance(label, str)
    ))
    st.markdown("#### Kết quả Agent")
    st.markdown(
        '<div style="display:flex;align-items:center;gap:0.85rem;margin:0.35rem 0 0.75rem">'
        f'{risk_score_ring(score)}<span style="line-height:1.6">'
        f'<strong>Điểm rủi ro · {escape(risk)}</strong><br>'
        f'Tuyến dự kiến · {escape(route)}<br>'
        f'Đề xuất · {escape(proposal)} | Thực thi · {escape(status)}</span></div>',
        unsafe_allow_html=True,
    )
    artifacts = execution.get("artifacts") or []
    if artifacts:
        st.dataframe([
            {
                "Tệp mồi": item["artifact_name"],
                "Kết quả": (
                    "Chưa xác minh thay đổi" if item["status"] == "executed"
                    and item.get("event_id") not in verified_artifact_ids
                    else RESULT_LABELS.get(item["status"], "Chưa ghi nhận")
                ),
                "Mã sự kiện": item.get("event_id"),
            }
            for item in artifacts
        ], hide_index=True, width="stretch")
    if evidence:
        st.write("Tín hiệu quyết định · " + ", ".join(evidence))
    if decision.get("reason"):
        with st.expander("Lý do gốc trong log"):
            st.text(str(decision["reason"]))


def quiet_artifact_result(execution, verified_artifact_ids):
    return (
        execution.get("status") in {"unchanged", "already_applied"}
        or (
            execution.get("status") == "executed"
            and (execution.get("action") == "update_artifact" or execution.get("artifact_name"))
            and execution.get("event_id") not in verified_artifact_ids
        )
    )


def render_model_response(cycle, verified_artifact_ids):
    trace = cycle.get("model_response")
    if not trace:
        return
    proposal = trace.get("proposal") or {}
    validation = trace.get("validation") or {}
    execution = cycle.get("execution") or {}
    st.markdown("#### Quyết định của mô hình")
    st.caption(f"{trace.get('model', 'Qwen')} · Thời gian chọn phản hồi {trace['selection_seconds']:.3f} giây")
    if trace.get("policy_reason"):
        st.info(trace["policy_reason"])
    commands = cycle.get("commands") or []
    if commands:
        with st.expander("Hành vi quan sát trong phiên"):
            for row in commands:
                behaviors = ", ".join(row.get("behaviors") or []) or "Chưa phân loại"
                st.text(f"{row.get('command') or ''} · {behaviors}")
    if proposal:
        artifacts = ", ".join(filter(None, [
            proposal.get("artifact_name"), *proposal.get("additional_artifacts", []),
        ]))
        action = proposal["action"]
        st.text(f"Qwen đề xuất · {ACTION_LABELS.get(action, action)}" + (f" · {artifacts}" if artifacts else ""))
        selected_api = trace.get("selected_api")
        if selected_api:
            st.markdown("**Tool API được Qwen lựa chọn**")
            st.code(f"{selected_api['method']} {selected_api['path']}", language="text")
        elif action == "observe_only":
            st.caption("Chỉ quan sát · không yêu cầu cập nhật qua API")
        elif action in {"update_artifact", "increase_monitoring"}:
            st.caption("Chu kỳ cũ · chưa có bản ghi endpoint API được chọn.")
        if proposal.get("reason"):
            with st.expander("Lý do gốc từ Qwen"):
                st.text(proposal["reason"])
    react = trace.get("react")
    if react:
        st.markdown("**Vòng phản hồi ReAct**")
        st.caption(f"Điều kiện dừng: {react.get('stop_reason')} · {react.get('elapsed_seconds', 0):.3f} giây")
        rows = []
        for step in react.get("steps", []):
            feedback = step.get("observation") or {}
            rows.append({"Bước": step.get("step"), "Hành động": step.get("action"),
                         "Tệp mồi": step.get("artifact_name"), "API": feedback.get("tool_status"),
                         "Đối chiếu trạng thái": feedback.get("confirmed"),
                         "Lỗi": step.get("verification_error") or step.get("selection_error")})
        if rows:
            st.dataframe(rows, hide_index=True, width="stretch")
        with st.expander("Đề xuất và phản hồi từng bước"):
            st.json(react.get("steps", []))
    if trace.get("pin_policy_reason"):
        st.caption(trace["pin_policy_reason"])
    if validation.get("status") == "blocked":
        st.warning(f"Đề xuất bị chặn. {validation.get('reason')}")
    elif proposal and validation.get("status") == "accepted":
        st.caption("Chính sách · Đề xuất hợp lệ")
    calls = execution.get("artifacts") or [execution]
    api_rows = []
    for item in calls:
        call = item.get("api_call")
        if call:
            event_id = item.get("event_id")
            status = item.get("status")
            if quiet_artifact_result(item, verified_artifact_ids):
                status = "Chưa xác minh thay đổi" if status == "executed" else RESULT_LABELS.get(status, status)
            else:
                status = RESULT_LABELS.get(status, status)
            api_rows.append({
                "Tool API thực tế": f"{call['method']} {call['path']}",
                "Tệp mồi": item.get("artifact_name") or "—",
                "Kết quả API": call.get("response_status") or "—",
                "Trạng thái": status,
                "Mã sự kiện / giám sát": event_id or item.get("monitoring_id") or "—",
            })
    if api_rows:
        st.markdown("**Lịch sử thực thi Tool API trong chu kỳ**")
        st.dataframe(api_rows, hide_index=True, width="stretch")
    if not quiet_artifact_result(execution, verified_artifact_ids):
        status = execution.get("status", "not_executed")
        event_id = execution.get("event_id")
        st.text(f"Agent thực thi · {RESULT_LABELS.get(status, status)}" + (f" · Sự kiện {event_id}" if event_id else ""))


try:
    api = API(base_url, api_key)
except ValueError as error:
    st.error(str(error))
    st.stop()


def demo_pin_state(ip):
    try:
        return read_pin_state(ip)
    except (OSError, sqlite3.Error):
        return None


def render_route_card(route, live_ips, event, live_count):
    title, kind = {
        "allow_normal": ("Normal · 2224", "normal"),
        "route_to_decoy": ("SSH Decoy · 2225", "decoy"),
        "route_to_honeypot": ("Cowrie Honeypot · 2226", "honeypot"),
    }[route]
    if live_count is None:
        status_class, status_text = "pending", "Chưa đọc được trạng thái TCP"
    elif live_count:
        status_class, status_text = "connected", f"Đang kết nối TCP · {live_count}"
    else:
        status_class, status_text = "pending", "Đang chờ kết nối"

    if live_ips:
        source_label = "IP đang kết nối · " + ", ".join(sorted(live_ips))
    elif event:
        source_label = f"IP gần nhất · {event['src_ip']}"
    else:
        source_label = "Chưa ghi nhận IP"
    detail = ""
    if event:
        result = {
            "connected": "TCP thành công",
            "backend_error": "Lỗi backend",
            "setup_failed": "Lỗi thiết lập",
        }.get(event.get("status"), "Chưa rõ kết quả")
        detail = (
            f"Lần gần nhất · {escape(display_time(event.get('timestamp')))}"
            f" · {result}"
        )

    st.markdown(
        f'<div class="route-card {kind} {"waiting" if not live_count else ""}">'
        f'<div class="route-label">{escape(source_label)}</div>'
        f'<div class="route-name">{title}</div>'
        f'<span class="route-status {status_class}">{status_text}</span>'
        f'<div class="route-detail">{detail}</div></div>',
        unsafe_allow_html=True,
    )


def render_artifact_history(sid, history, sessions):
    updates = [
        row for row in history
        if row.get("action") == "update_artifact" and isinstance(row.get("id"), int)
    ]
    if not updates:
        return

    st.markdown("#### Thay đổi tệp mồi")
    st.caption("Bấm một dòng để xem toàn bộ nội dung tệp trước và sau lần cập nhật.")
    selection = st.dataframe(
        history_rows(updates), hide_index=True, width="stretch",
        key=f"artifact_updates_{sid}_{len(updates)}",
        on_select="rerun", selection_mode="single-row",
    ).selection.rows
    if not selection:
        return

    event = updates[selection[0]]
    try:
        snapshot = api.get(
            f"/sessions/{segment(sid)}/deception-history/{event['id']}/artifact"
        ).get("snapshot")
    except ValueError as error:
        st.warning(f"Chưa đọc được bản lưu nội dung. {error}")
    else:
        if snapshot is None:
            st.info("Sự kiện này được ghi khi chưa lưu nội dung tệp. Chạy lại kịch bản để có bản trước và sau.")
        else:
            if snapshot["content_before"] == snapshot["content_after"]:
                return
            st.text(f"Áp dụng lúc {display_time(event['timestamp'])} · Phiên kích hoạt {sid}")
            st.text(f"Tệp mồi /root/{snapshot['filename']}")
            before, after = st.columns(2)
            for column, title, contents in (
                (before, "Trước khi cập nhật", snapshot["content_before"]),
                (after, "Sau khi cập nhật", snapshot["content_after"]),
            ):
                column.markdown(f"**{title}**")
                if contents is None:
                    column.info("Không có bản trước lần cập nhật.")
                else:
                    column.code(contents, language="text", wrap_lines=True)

    st.markdown("##### Diễn biến phiên Cowrie")
    st.dataframe(artifact_session_timeline(event, sessions), hide_index=True, width="stretch")
    st.caption("Mốc cập nhật là lúc Tool API ghi tệp. Bảng phiên đối chiếu thời gian mở và đóng với mốc đó. "
               "Để xác nhận nội dung hiển thị trong một phiên, đối chiếu kết quả đọc tệp trong phiên đó.")


@st.fragment(run_every=5 if auto_refresh else None)
def render_dashboard():
    try:
        statistics = api.get("/statistics")  # Authenticated before local logs are read.
        health = api.get("/health")
        observed_sessions = api.get("/agent-sessions").get("sessions")
        ip_rows = observed_ip_rows(observed_sessions)
        scoped_rows = observed_ip_rows(sessions_in_live_window(
            observed_sessions, st.session_state["dacn_live_started_at"]
        )) if live_mode else ip_rows

    except ValueError as error:
        st.error(str(error) + ". Kiểm tra API key và địa chỉ API.")
        return

    st.caption(f"API: {'OK' if health.get('status') == 'ok' else 'chưa rõ'} · "
               f"Agent nền (local): {service_status('cyber-realtime-agent.service')} · "
               f"Gateway (local): {service_status('cyber-gateway.service')} · "
               f"Cập nhật: {datetime.now(timezone(timedelta(hours=7))).strftime('%H:%M:%S')}")
    # TCP status is live across all connections; previous closed connection details
    # are hidden in live mode, without altering Gateway's journal or pin store.
    gateway_journal = recent_gateway_connections(include_closes=True)
    sockets = gateway_open_sockets()
    counts, live_ips, last_routes, pending_ips = gateway_route_cards(gateway_journal, sockets)
    visible_gateway = gateway_journal
    if live_mode:
        cutoff = st.session_state["dacn_live_started_at"]
        visible_gateway = [event for event in gateway_journal
                           if (when := event_timestamp(event.get("timestamp"))) is not None
                           and when >= cutoff]
        _, _, last_routes, _ = gateway_route_cards(visible_gateway, None)

    st.markdown("### Kết nối SSH qua Gateway · 2223")
    st.caption("Trạng thái TCP hiện tại; độc lập với phạm vi phiên phân tích.")
    cards = st.columns(3)
    for column, route in zip(cards, counts):
        with column:
            count = counts[route] if sockets is not None else None
            render_route_card(route, live_ips[route], last_routes.get(route), count)
    for ip in sorted(pending_ips):
        st.caption(f"{ip} · Có kết nối TCP tới Gateway đang chờ đối chiếu tuyến.")
    with st.expander("Lịch sử Gateway · lượt theo dõi mới" if live_mode else "Lịch sử Gateway"):
        if visible_gateway:
            st.dataframe(connection_rows(visible_gateway, sockets)[:24], hide_index=True, width="stretch")
        else:
            st.caption("Chưa ghi nhận kết nối trong phạm vi đang xem.")

    st.markdown("### Nguồn quan sát Multi-IP · tích lũy")
    c1, c2, c3 = st.columns(3)
    c1.metric("IP có phiên đã ghi nhận", len(ip_rows))
    c2.metric("Phiên đã ghi nhận", sum(row["sessions"] for row in ip_rows))
    c3.metric("Phiên chưa có thời điểm đóng", sum(row["open_sessions"] for row in ip_rows))
    st.caption("Tổng hợp từ phiên telemetry; không phải số kết nối TCP đang mở hay số IP đã được AI phân tích.")
    if live_mode:
        st.caption("Số liệu Multi-IP ở trên là lịch sử tích lũy, không phải kết quả của lượt theo dõi mới.")
        if not scoped_rows:
            st.info("Đang chờ phiên SSH mới")
            st.caption("Chờ telemetry mới từ Decoy/Cowrie. Phiên cũ vẫn được lưu trong Lịch sử phiên.")
            for column, label in zip(st.columns(4), ("Rule", "SLM", "Cache", "Risk Score")):
                column.metric(label, "—")
            return
    elif not scoped_rows:
        st.info("Chưa có phiên telemetry để điều tra.")
        return
    with st.expander("Danh sách IP quan sát", expanded=not presentation_mode):
        st.dataframe([{"IP nguồn": row["src_ip"], "Số phiên": row["sessions"],
                       "Chưa đóng": row["open_sessions"],
                       "Hoạt động gần nhất": display_time(row["latest_activity"])}
                      for row in scoped_rows], hide_index=True, width="stretch")
    ips = [row["src_ip"] for row in scoped_rows]
    auto_ip = st.toggle("Tự theo dõi IP hoạt động gần nhất", key="dacn_auto_ip", value=True)
    selected = st.session_state.get("dacn_selected_ip")
    if auto_ip or selected not in ips:
        selected = ips[0]
    if auto_ip:
        src_ip = selected
        st.caption(f"IP đang xem tự động · {src_ip}")
    else:
        if st.session_state.get("_overview_ip_select") not in ips:
            st.session_state["_overview_ip_select"] = selected
        src_ip = st.selectbox("Chọn IP xem chi tiết", ips, key="_overview_ip_select")
    st.session_state["dacn_selected_ip"] = src_ip
    try:
        sessions = api.get(f"/ips/{segment(src_ip)}/sessions").get("sessions", [])
    except ValueError as error:
        st.error(str(error))
        return

    if live_mode:
        try:
            sessions = sessions_in_live_window(sessions, st.session_state["dacn_live_started_at"])
        except ValueError as error:
            st.error(str(error))
            return
    render_analysis_progress(src_ip, sessions)

    # Local service/log data are meaningful only for this Tester project.

    # Recent recorded analysis sources, not a count of live connections.
    recent_cycles = local_cycles(limit=100)
    analyzed_ips = sorted({row["src_ip"] for row in recent_cycles
                           if isinstance(row.get("src_ip"), str) and row["src_ip"]})
    if analyzed_ips:
        preview = ", ".join(analyzed_ips[:5])
        if len(analyzed_ips) > 5:
            preview += f" (+{len(analyzed_ips) - 5} IP)"
        st.caption(f"IP có nhật ký phân tích gần đây: {len(analyzed_ips)} · {preview} "
                   f"· Trong {len(recent_cycles)} chu kỳ lưu gần nhất")
    else:
        st.caption("Chưa có nhật ký chu kỳ phân tích cục bộ.")
    if not presentation_mode:
        metrics = st.columns(4)
        for column, label, value in zip(metrics,
                ("Tổng phiên · toàn hệ thống", "Tổng lệnh · toàn hệ thống", "SSH thất bại · toàn hệ thống", "Phiên của IP đang chọn"),
                (statistics.get("total_sessions", "—"), statistics.get("total_commands", "—"), statistics.get("failed_logins", "—"), len(sessions))):
            column.metric(label, value)

    pin_state = demo_pin_state(src_ip)
    if pin_state is None:
        next_route = "Chưa đọc được trạng thái chuyển hướng"
    elif pin_state.get("pinned_at") is not None:
        next_route = "Đã bật chuyển hướng sang Cowrie cho kết nối mới"
    else:
        next_route = "Chưa bật chuyển hướng sang Cowrie"
    st.caption(f"IP đang điều tra · {src_ip} · {next_route}")

    st.markdown(f"### {'Theo dõi phiên mới' if live_mode else 'Lịch sử phiên'} · {src_ip}")
    all_sessions = sessions

    if not sessions:
        st.info("Đang chờ phiên SSH mới của IP này." if live_mode else "Chưa có phiên Cowrie cho IP này.")
        return
    sessions_by_id = {row["session_id"]: row for row in sessions if row.get("session_id")}
    session_ids = sorted(sessions_by_id, key=lambda value: (
        event_timestamp(sessions_by_id[value].get("start_time")) or 0, value
    ), reverse=True)[:200]
    if not session_ids:
        st.warning("API chưa trả session_id hợp lệ.")
        return
    saved_sessions = st.session_state.setdefault("selected_sessions_by_ip", {})
    selection_key = f"selected_cowrie_session_{src_ip}"
    if follow_latest:
        st.session_state[selection_key] = session_ids[0]
    elif st.session_state.get(selection_key) not in session_ids:
        saved = saved_sessions.get(src_ip)
        st.session_state[selection_key] = saved if saved in session_ids else session_ids[0]
    sid = st.selectbox(
        "Phiên Cowrie", session_ids, key=selection_key, disabled=follow_latest,
        format_func=lambda value: f"{value} · {display_time(sessions_by_id[value].get('start_time'))}",
    )
    saved_sessions[src_ip] = sid

    try:
        commands = api.get(f"/sessions/{segment(sid)}/commands").get("commands", [])
        events = api.get(f"/sessions/{segment(sid)}/events").get("events", [])
        history = api.get(f"/sessions/{segment(sid)}/deception-history").get("events", [])
    except ValueError as error:
        st.error(str(error))
        return
    verified_artifact_ids = {
        row["id"] for row in history
        if row.get("action") == "update_artifact"
        and row.get("content_changed") is True and isinstance(row.get("id"), int)
    }
    history = [
        row for row in history
        if row.get("action") != "update_artifact" or row.get("id") in verified_artifact_ids
    ]
    cycles = local_cycles(session_id=sid, src_ip=src_ip)
    closed = any(row.get("event_type") == "session_end" for row in events)
    st.caption(f"IP {src_ip} · Phiên {sid} · {len(commands)} lệnh · {len(history)} sự kiện deception · "
               f"{'Đã đóng' if closed else 'Chưa thấy sự kiện đóng phiên'}")
    if presentation_mode:
        latest = cycles[-1] if cycles else {}
        render_model_response(latest, verified_artifact_ids)
        if latest:
            render_decision_summary(latest, verified_artifact_ids)
        decision = latest.get("decision") or {}
        execution = latest.get("execution") or {}
        risk_level = decision.get("risk_level")
        risk = {"high": "Cao", "medium": "Trung bình", "low": "Thấp"}.get(risk_level, "Chưa có kết quả")
        artifact_results = execution.get("artifacts") or []
        if artifact_results:
            updated_artifacts = [
                row["artifact_name"] for row in artifact_results
                if row["status"] == "executed" and row.get("event_id") in verified_artifact_ids
            ]
        else:
            artifact = execution.get("artifact_name")
            updated_artifacts = [artifact] if artifact and not quiet_artifact_result(execution, verified_artifact_ids) else []
        executed = bool(updated_artifacts) or (
            execution.get("status") == "executed"
            and not quiet_artifact_result(execution, verified_artifact_ids)
        )

        def safe(value):
            return escape(str(value))

        score = decision.get("risk_score")
        stats = [
            ("Phiên quan sát", statistics.get("total_sessions", "—")),
            ("Lệnh ghi nhận", statistics.get("total_commands", "—")),
            ("SSH thất bại", statistics.get("failed_logins", "—")),
        ]
        stages = [
            ("Nguồn quan sát", src_ip, True),
            ("Ghi nhận phiên", f"{len(commands)} lệnh", bool(commands or events)),
            ("Phân tích hành vi", f"Rủi ro: {risk}", bool(latest)),
            ("Phản hồi", "Đã thực thi" if executed else "Chưa ghi nhận", executed),
        ]
        stats_html = "".join(f"<div><b>{safe(value)}</b><span>{label}</span></div>" for label, value in stats)
        stats_html += f'<div>{risk_score_ring(score)}<span>Điểm rủi ro phiên</span></div>'
        stages_html = "".join(
            f'<div class="{"seen" if seen else ""}"><b>{title}</b><span>{safe(detail)}</span></div>'
            for title, detail, seen in stages
        )
        sessions_html = "".join(
            f'<li class="{"picked" if row["session_id"] == sid else ""}">'
            f'<b>{safe(row["session_id"])}</b><span>{safe(display_time(row.get("start_time")))}</span></li>'
            for row in sessions[:8] if row.get("session_id")
        )
        event_labels = {
            "connection": "Kết nối honeypot", "login_success": "Đăng nhập thành công",
            "login_failed": "Đăng nhập thất bại", "session_end": "Kết thúc phiên",
        }
        timeline = [(str(row.get("timestamp") or ""), event_labels[row["event_type"]])
                    for row in events if row.get("event_type") in event_labels]
        if latest:
            message = "Đã ghi nhận phân tích và thực thi phản hồi" if executed else "Đã ghi nhận kết quả phân tích"
            timeline.append((str(latest.get("timestamp") or ""), message))
        events_html = "".join(
            f'<span><b>{safe(display_time(stamp))}</b> {safe(message)}</span>'
            for stamp, message in sorted(timeline, key=lambda entry: entry[0], reverse=True)[:4]
        ) or "<span>Chưa có sự kiện để hiển thị</span>"
        updated_at = datetime.now(timezone(timedelta(hours=7))).strftime("%H:%M:%S")
        refresh = "Tự cập nhật mỗi 5 giây" if auto_refresh else "Tự cập nhật đang tắt"
        artifact_html = (
            f'<p>Tệp mồi đã cập nhật · {safe(", ".join(updated_artifacts))}</p>'
            if updated_artifacts else ""
        )

        st.markdown(
            """<style>
            .watchboard{color:#e5f2fa;background:#071722;border:1px solid #245064;border-radius:16px;padding:20px}
            .wb-head{display:flex;justify-content:space-between;gap:12px;align-items:baseline;margin-bottom:16px}
            .wb-head h2{margin:0;font-size:26px}.wb-head > span,.watchboard p{color:#a5bfcc;font-size:13px}
            .wb-stats,.wb-flow{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px}
            .wb-stats div,.wb-flow div{padding:12px;background:#0c2431;border:1px solid #235062;border-radius:9px}
            .wb-stats b{font-size:25px;color:#a1edf7}.wb-stats span,.wb-flow span{display:block;color:#a5bfcc;font-size:12px}
            .wb-body{display:grid;grid-template-columns:minmax(0,2.4fr) minmax(190px,1fr);gap:12px;margin-top:12px}
            .wb-map,.wb-recent{padding:16px;border:1px solid #245064;border-radius:10px}
            .wb-map{background-color:#0a1c29;background-image:linear-gradient(#56bee50e 1px,transparent 1px),linear-gradient(90deg,#56bee50e 1px,transparent 1px);background-size:22px 22px}
            .wb-flow{margin:32px 0}.wb-flow div{position:relative;overflow-wrap:anywhere}
            .wb-flow div:not(:last-child):after{content:"";position:absolute;right:-11px;top:50%;width:10px;border-top:1px solid #74c7d5}
            .wb-flow .seen{border-color:#68cddd}.wb-high .wb-flow div:nth-child(3){border-color:#f98f91}
            .wb-recent ul{list-style:none;padding:0;margin:8px 0}.wb-recent li{display:flex;justify-content:space-between;gap:8px;padding:6px;border-bottom:1px solid #1e3a49;font-size:12px;overflow-wrap:anywhere}
            .wb-recent .picked{color:#a1edf7;background:#12313e}.wb-recent span{white-space:nowrap}
            .wb-events{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}.wb-events span{font-size:12px;background:#112c38;padding:6px 9px;border-radius:5px}.wb-events b{color:#a1edf7}
            @media(max-width:920px){.wb-body{grid-template-columns:1fr}}
            @media(max-width:650px){.wb-stats,.wb-flow{grid-template-columns:repeat(2,minmax(0,1fr))}.wb-flow div:after{display:none}}
            </style>"""
            f'<section class="watchboard {"wb-high" if risk_level == "high" else ""}">'
            f'<header class="wb-head"><h2>Giám sát honeypot</h2><span>{refresh} · {updated_at}</span></header>'
            f'<div class="wb-stats">{stats_html}</div>'
            f'<div class="wb-body"><section class="wb-map"><h3>Luồng phiên đang xem</h3>'
            f'<div class="wb-flow">{stages_html}</div>{artifact_html}</section>'
            f'<aside class="wb-recent"><h3>Phiên gần đây</h3><ul>{sessions_html}</ul></aside></div>'
            f'<div class="wb-events" aria-label="Diễn biến phiên">{events_html}</div></section>',
            unsafe_allow_html=True,
        )
        render_artifact_history(sid, history, all_sessions)
        return

    ai_tab, command_tab, action_tab, session_tab = st.tabs([
        "Phân tích Agent", "Lệnh & telemetry", "Deception timeline", "Danh sách phiên"])
    with ai_tab:
        if not cycles:
            st.info("Phiên này chưa có log phân tích có cấu trúc. Log mới được ghi sau khi cài instrumentation và khởi động lại Agent.")
            st.caption("Có thể xem lệnh và lịch sử deception ở các tab bên cạnh. Không suy đoán phân loại AI từ nội dung lệnh cũ.")
        else:
            cycle = st.selectbox("Chu kỳ phân tích", list(reversed(cycles)),
                format_func=lambda row: f"{display_time(row['timestamp'])} · {row['cycle_id'][:8]}", key="cycle_select")
            render_model_response(cycle, verified_artifact_ids)
            render_decision_summary(cycle, verified_artifact_ids)
            counts = cycle.get("source_counts", {})
            cols = st.columns(4)
            for col, title, key in zip(cols, ("Điều kiện nhận diện", "SLM", "Cache", "Phân tích (giây)"), ("rule", "llm", "cache", None)):
                value = counts.get(key, 0) if key else cycle.get("analysis_seconds")
                col.metric(title, f"{value:.2f}" if key is None and isinstance(value, (float, int)) else value if value is not None else "—")
            source_labels = {
                "rule": "Điều kiện nhận diện",
                "llm": "SLM",
                "cache": "Cache",
                "unknown": "Chưa rõ",
            }
            source_filter = st.multiselect(
                "Lọc nguồn phân loại",
                list(source_labels),
                default=list(source_labels),
                format_func=source_labels.__getitem__,
            )
            for index, row in enumerate(cycle.get("commands", []), 1):
                source = row.get("display_source", "unknown")
                if source not in source_filter:
                    continue
                with st.expander(f"{index:02d} · {source_labels[source]} · {str(row.get('command', ''))[:110]}"):
                    st.code(str(row.get("command", "")), language="bash")
                    c1, c2, c3 = st.columns(3)
                    c1.write("**Hành vi**")
                    c1.write(", ".join(row.get("behaviors") or []) or "Chưa nhận diện được hành vi")
                    c2.write("**Suspicious**")
                    c2.write(str(row.get("suspicious")))
                    c3.write("**Confidence phân loại**")
                    c3.write(str(row.get("confidence")))
                    reason = escape(str(row.get("reason") or "Chưa có giải thích"))
                    st.markdown(
                        f'<div class="agent-command-reason">{reason}</div>',
                        unsafe_allow_html=True,
                    )
                    inference = row.get("context_analysis")
                    if isinstance(inference, dict):
                        st.write("**SLM – Nhận định ngữ cảnh (giả thuyết)**")
                        st.write(inference["intent"], "·", inference["reason"])
                        st.caption(f"Lệnh liên quan: {inference['evidence_indices']} · Confidence: {inference['confidence']}")
                    if source == "cache":
                        st.caption(f"Tái sử dụng phân loại; nguồn gốc: {row.get('classification_source') or 'chưa rõ'}")
            st.caption("Lý do là giải thích của bộ phân loại; không phải bản ghi suy nghĩ nội bộ của model.")
            st.download_button("Tải JSON chu kỳ", json.dumps(cycle, ensure_ascii=False, indent=2),
                               file_name=f"dacn_cycle_{cycle['cycle_id']}.json", mime="application/json")
    with command_tab:
        st.markdown("#### Lệnh theo thứ tự thời gian")
        st.dataframe([{"Thời gian (VN)": display_time(row.get("timestamp")), "Lệnh": row.get("command")} for row in commands], hide_index=True, width="stretch")
        with st.expander("Sự kiện Cowrie"):
            st.dataframe([{"Thời gian (VN)": display_time(row.get("timestamp")),
                "Loại": row.get("event_type"), "Sự kiện": row.get("event_id"),
                "Thông điệp": row.get("message")} for row in events], hide_index=True, width="stretch")
    with action_tab:
        render_artifact_history(sid, history, all_sessions)
        other_actions = [row for row in history if row.get("action") != "update_artifact"]
        if other_actions:
            with st.expander("Các hành động khác"):
                st.dataframe(history_rows(other_actions), hide_index=True, width="stretch")
    with session_tab:
        st.caption("Hiển thị tối đa 200 phiên mới nhất của IP đang chọn.")
        st.dataframe([{key: row.get(key) for key in ("session_id", "src_ip", "start_time", "end_time")} for row in sessions[:200]], hide_index=True, width="stretch")


render_dashboard()
