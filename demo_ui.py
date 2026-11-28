"""Honeypot monitoring dashboard. Run: python -m streamlit run demo_ui.py"""
from datetime import datetime, timezone, timedelta
from html import escape
import json

import streamlit as st
from dashboard.data import (API, segment, valid_ip, local_cycles, latest_gateway_route,
                            service_status, display_time, history_rows)

st.set_page_config(page_title="Giám sát honeypot · Deception Operations", page_icon="◈", layout="wide")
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
@media(max-width:750px){.hero{display:block}.live{display:inline-block;margin-top:18px}.hero h1{font-size:27px}}
</style>""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("### ◈ Giám sát honeypot")
    st.caption("DECEPTION OPERATIONS")
    st.divider()
    st.markdown("**Kết nối dữ liệu**")
    base_url = st.text_input("Tool API", value="http://127.0.0.1:8000", disabled=True,
                             help="Kết nối được thực hiện từ tiến trình dashboard trên Tester.")
    api_key = st.text_input("Tool API key", type="password", help="Dùng key hiện có; không lưu vào mã nguồn hay file cấu hình dashboard.")
    ip_text = st.text_input("IP nguồn", value="192.168.255.130")
    presentation_mode = st.toggle("Chế độ trình chiếu", value=True)
    auto_refresh = st.toggle("Tự cập nhật mỗi 5 giây", value=True)
    follow_latest = st.toggle(
        "Theo phiên mới nhất", value=True, key="follow_latest"
    )
    st.caption("Tắt theo phiên mới nhất để chọn lại phiên cũ.")

    st.button("Làm mới", width="stretch")
    st.divider()
    st.caption("NGUỒN PHÂN LOẠI")
    st.markdown("**Điều kiện nhận diện** · Đối chiếu lệnh quan sát được\n\n**LLM** · Kết quả model\n\n**Cache** · Tái dùng phân loại đã có\n\n**Chưa rõ** · Thiếu metadata")
    st.divider()
    st.caption("Thời gian hiển thị: Việt Nam · UTC+7")

if not presentation_mode:
    st.markdown("""<div class="hero"><div><div class="eyebrow">ADAPTIVE CYBER DECEPTION</div>
    <h1>Deception Operations</h1><p>Theo dõi phiên xâm nhập, phân tích hành vi và phản ứng của Agent.</p></div>
    </div>""", unsafe_allow_html=True)

if not api_key:
    st.info("Nhập Tool API key ở thanh bên để đọc dữ liệu của hệ thống.")
    st.caption("Dashboard dùng các GET API hiện có và log chu kỳ cục bộ. Không cần chạy Agent từ giao diện.")
    st.stop()

try:
    src_ip = valid_ip(ip_text)
    api = API(base_url, api_key)
except ValueError as error:
    st.error(str(error))
    st.stop()


@st.fragment(run_every=5 if auto_refresh else None)
def render_dashboard():
    try:
        statistics = api.get("/statistics")  # Authenticated before local logs are read.
        health = api.get("/health")
        sessions = api.get(f"/ips/{segment(src_ip)}/sessions").get("sessions", [])
    except ValueError as error:
        st.error(str(error) + ". Kiểm tra API key và địa chỉ API.")
        return

    # Local service/log data are meaningful only for this Tester project.
    st.caption(f"API: {'OK' if health.get('status') == 'ok' else 'chưa rõ'} · "
               f"Agent nền (local): {service_status('cyber-realtime-agent.service')} · "
               f"Gateway (local): {service_status('cyber-gateway.service')} · "
               f"Cập nhật: {datetime.now(timezone(timedelta(hours=7))).strftime('%H:%M:%S')}")
    if not presentation_mode:
        metrics = st.columns(4)
        for column, label, value in zip(metrics,
                ("Tổng phiên · toàn hệ thống", "Tổng lệnh · toàn hệ thống", "SSH thất bại · toàn hệ thống", "Phiên của IP đang chọn"),
                (statistics.get("total_sessions", "—"), statistics.get("total_commands", "—"), statistics.get("failed_logins", "—"), len(sessions))):
            column.metric(label, value)

    route_event = latest_gateway_route(src_ip)
    st.markdown("### Tuyến Gateway của kết nối gần nhất")
    if route_event:
        route_label = {"allow_normal": "Normal", "route_to_honeypot": "Honeypot"}
        backend_status = {"connected": "Đã kết nối TCP", "backend_error": "Lỗi kết nối backend"}
        st.write(route_label[route_event["route"]])
        st.caption(
            f"{src_ip} · {route_event.get('backend', '—')} · "
            f"{display_time(route_event.get('timestamp'))} · "
            f"{backend_status.get(route_event.get('status'), '—')}"
        )
    else:
        st.caption("Chưa có log Gateway cho IP này trong các dòng nhật ký gần nhất.")

    if not sessions:
        st.info("Chưa có phiên cho IP này. Kiểm tra IP quan sát được qua gateway.")
        return
    session_ids = [row["session_id"] for row in sessions if row.get("session_id")]
    if not session_ids:
        st.warning("API chưa trả session_id hợp lệ.")
        return
    st.markdown("### Điều tra phiên")
    if follow_latest:
        st.session_state["selected_session"] = session_ids[0]
    sid = st.selectbox(
        "Session", session_ids[:200], key="selected_session", disabled=follow_latest
    )

    try:
        commands = api.get(f"/sessions/{segment(sid)}/commands").get("commands", [])
        events = api.get(f"/sessions/{segment(sid)}/events").get("events", [])
        history = api.get(f"/sessions/{segment(sid)}/deception-history").get("events", [])
    except ValueError as error:
        st.error(str(error))
        return
    cycles = local_cycles(session_id=sid, src_ip=src_ip)
    closed = any(row.get("event_type") == "session_end" for row in events)
    st.caption(f"SESSION {sid} · {len(commands)} lệnh · {len(history)} sự kiện deception · "
               f"{'Đã đóng' if closed else 'Chưa thấy sự kiện đóng phiên'}")

    if presentation_mode:
        latest = cycles[-1] if cycles else {}
        decision = latest.get("decision") or {}
        execution = latest.get("execution") or {}
        risk_level = decision.get("risk_level")
        risk = {"high": "Cao", "medium": "Trung bình", "low": "Thấp"}.get(risk_level, "Chưa có kết quả")
        executed = execution.get("status") == "executed"

        def safe(value):
            return escape(str(value))

        score = decision.get("risk_score")
        stats = [
            ("Phiên quan sát", statistics.get("total_sessions", "—")),
            ("Lệnh ghi nhận", statistics.get("total_commands", "—")),
            ("SSH thất bại", statistics.get("failed_logins", "—")),
            ("Điểm rủi ro phiên", score if score is not None else "—"),
        ]
        stages = [
            ("Nguồn quan sát", src_ip, True),
            ("Honeypot", f"{len(commands)} lệnh ghi nhận", bool(commands or events)),
            ("Phân tích hành vi", f"Rủi ro: {risk}", bool(latest)),
            ("Phản hồi", "Đã thực thi" if executed else "Chưa ghi nhận", executed),
        ]
        stats_html = "".join(f"<div><b>{safe(value)}</b><span>{label}</span></div>" for label, value in stats)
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
        artifact = execution.get("artifact_name")
        artifact_html = f'<p>Tệp mồi được cập nhật: {safe(artifact)}</p>' if executed and artifact else ""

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
            decision = cycle.get("decision", {})
            execution = cycle.get("execution", {})
            action = decision.get("recommended_action") or "Chưa có quyết định"
            st.markdown('<div class="summary"><div class="label">QUYẾT ĐỊNH ĐÃ GHI NHẬN</div>'
                f'<div class="value">{escape(str(action))}</div>'
                f'<span class="pill">Risk: {escape(str(decision.get("risk_level") or "—"))}</span>'
                f'<span class="pill">Thực thi: {escape(str(execution.get("status") or "—"))}</span>'
                f'<div class="reason">{escape(str(decision.get("reason") or "Chưa có lý do"))}</div></div>', unsafe_allow_html=True)
            counts = cycle.get("source_counts", {})
            cols = st.columns(4)
            for col, title, key in zip(cols, ("Điều kiện nhận diện", "LLM", "Cache", "Phân tích (giây)"), ("rule", "llm", "cache", None)):
                value = counts.get(key, 0) if key else cycle.get("analysis_seconds")
                col.metric(title, f"{value:.2f}" if key is None and isinstance(value, (float, int)) else value if value is not None else "—")
            source_labels = {
                "rule": "Điều kiện nhận diện",
                "llm": "LLM",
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
                    st.text(row.get("reason") or "Chưa có giải thích")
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
        st.markdown("#### Lịch sử hành động đã lưu qua API")
        st.dataframe(history_rows(history), hide_index=True, width="stretch")
        st.info("Sự kiện update_artifact chứng minh API ghi nhận cập nhật. Xác minh nội dung thay đổi trong cùng SSH cần report kiểm thử riêng.")
    with session_tab:
        st.caption("Hiển thị tối đa 200 phiên mới nhất của IP đang chọn.")
        st.dataframe([{key: row.get(key) for key in ("session_id", "src_ip", "start_time", "end_time")} for row in sessions[:200]], hide_index=True, width="stretch")


render_dashboard()
