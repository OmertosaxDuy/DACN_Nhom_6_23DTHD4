from gateway.demo_pins import is_pinned

import json
import os
import socket
import sqlite3
import threading
from datetime import datetime, timezone
from ipaddress import ip_address
from uuid import uuid4

GATEWAY_HOST = os.getenv("DACN_GATEWAY_HOST", "0.0.0.0")
GATEWAY_PORT = 2223

BACKENDS = {
    "route_to_decoy": ("127.0.0.1", 2225),
    "allow_normal": (
        "127.0.0.1",
        2224,
    ),
    "route_to_honeypot": (
        "127.0.0.1",
        2226,
    ),
}


def trusted_ssh_ips(value):
    return frozenset(str(ip_address(ip.strip())) for ip in value.split(",") if ip.strip())


TRUSTED_SSH_IPS = trusted_ssh_ips(os.getenv("DACN_PREAUTH_TRUSTED_IPS", ""))


def log_route_event(client_address, route, reason, backend, status, *, socket_inode, connection_id):
    event = {
        "src_ip": client_address[0],
        "src_port": client_address[1],
        "connection_id": connection_id,
        "route": route,
        "reason": reason,
        "backend": f"{backend[0]}:{backend[1]}",
        "status": status,
        "socket_inode": socket_inode,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "source_trust": "trusted" if route == "allow_normal" else "unrecognized",
    }
    prefix = "[ROUTE_CLOSE]" if status == "disconnected" else "[ROUTE_EVENT]"
    print(f"{prefix} {json.dumps(event, separators=(',', ':'))}", flush=True)


def pipe(source, destination):
    try:
        while True:
            data = source.recv(4096)

            if not data:
                break

            destination.sendall(data)

    except OSError:
        pass

    finally:
        try:
            destination.shutdown(socket.SHUT_WR)
        except OSError:
            pass

def handle_client(client_socket, client_address):
    print(
        f"[GATEWAY] Connection from "
        f"{client_address[0]}:{client_address[1]}"
    )

    source_ip = client_address[0]

    if source_ip in TRUSTED_SSH_IPS:
        route, reason = "allow_normal", "source_ip_trusted"
    else:
        try:
            if is_pinned(source_ip):
                route, reason = "route_to_honeypot", "agent_pin"
            else:
                route, reason = "route_to_decoy", "source_ip_not_trusted"
        except (OSError, sqlite3.Error):
            route, reason = "route_to_honeypot", "pin_state_unavailable"
    backend = BACKENDS[route]
    backend_host, backend_port = backend

    upstream = None
    connected = False
    connection_id = uuid4().hex
    socket_inode = None

    try:
        socket_inode = os.fstat(client_socket.fileno()).st_ino
        upstream = socket.create_connection(
            (
                backend_host,
                backend_port,
            ),
            timeout=10,
        )

        if route in {"route_to_decoy", "route_to_honeypot"}:
            destination = client_socket.getsockname()
            proxy_header = (
                f"PROXY TCP4 {client_address[0]} {destination[0]} "
                f"{client_address[1]} {destination[1]}\r\n"
            ).encode("ascii")
            upstream.sendall(proxy_header)
            print(
                f"[PROXY] original_client={client_address[0]}:"
                f"{client_address[1]} backend={backend_host}:{backend_port}",
                flush=True,
            )

        log_route_event(client_address, route, reason, backend, "connected",
                        socket_inode=socket_inode, connection_id=connection_id)
        connected = True

        # Clear connect timeout before bidirectional forwarding.
        upstream.settimeout(None)
        client_socket.settimeout(None)

        client_to_upstream = threading.Thread(
            target=pipe,
            args=(
                client_socket,
                upstream,
            ),
            daemon=True,
        )

        upstream_to_client = threading.Thread(
            target=pipe,
            args=(
                upstream,
                client_socket,
            ),
            daemon=True,
        )

        client_to_upstream.start()
        upstream_to_client.start()

        client_to_upstream.join()
        upstream_to_client.join()

    except Exception as exc:
        if not connected:
            log_route_event(client_address, route, reason, backend, "backend_error",
                            socket_inode=socket_inode, connection_id=connection_id)
        print(
            f"[GATEWAY ERROR] {exc}"
        )

    finally:
        try:
            client_socket.close()
        except OSError:
            pass

        if upstream is not None:
            try:
                upstream.close()
            except OSError:
                pass

        if connected:
            log_route_event(client_address, route, reason, backend, "disconnected",
                            socket_inode=socket_inode, connection_id=connection_id)
        print(f"[GATEWAY] Connection closed: {client_address[0]}:{client_address[1]}")

def main():
    server = socket.socket(
        socket.AF_INET,
        socket.SOCK_STREAM,
    )

    server.setsockopt(
        socket.SOL_SOCKET,
        socket.SO_REUSEADDR,
        1,
    )

    server.bind(
        (GATEWAY_HOST, GATEWAY_PORT)
    )

    server.listen(50)

    print("=" * 60)
    print("Adaptive Cyber Deception TCP Gateway")
    print(
        f"Listening on "
        f"{GATEWAY_HOST}:{GATEWAY_PORT}"
    )
    print("Routing backends:")
    for route, backend in BACKENDS.items():
        print(
              f"  {route} -> "
              f"{backend[0]}:{backend[1]}"
        )
    print("=" * 60)

    try:
        while True:
            client_socket, client_address = (
                server.accept()
            )

            thread = threading.Thread(
                target=handle_client,
                args=(
                    client_socket,
                    client_address,
                ),
                daemon=True,
            )

            thread.start()

    except KeyboardInterrupt:
        print()
        print("Gateway stopped.")

    finally:
        server.close()


if __name__ == "__main__":
    main()
