#!/usr/bin/env python3
"""A one-connection-at-a-time HTTP server on 127.0.0.1 for codex-call-loopback.bats.

usage: loopback-server.py DIR REPLY...

Writes its port to DIR/port and one JSON line per received request to DIR/requests:
{"method", "path", "headers" (names in lower case), "body", "raw_len"}.
The n-th request gets the n-th REPLY; the last one repeats. A REPLY is `drop` (read the whole request, then
close without answering), `hang` (read it, then never answer) or a file holding the raw HTTP response, in which {PORT} is replaced by this server's
port and {AUTH} by the value of the received Authorization header without `Bearer `, so a reply can quote the
credential back.
"""
import json, os, socket, sys


def read_request(conn):
    data = b""
    while b"\r\n\r\n" not in data:
        chunk = conn.recv(65536)
        if not chunk:
            return None
        data += chunk
    head, _, body = data.partition(b"\r\n\r\n")
    lines = head.decode("latin-1").split("\r\n")
    method, path, _ = lines[0].split(" ", 2)
    headers = {k.strip().lower(): v.strip() for k, _, v in (l.partition(":") for l in lines[1:])}
    if headers.get("expect", "").lower() == "100-continue":
        conn.sendall(b"HTTP/1.1 100 Continue\r\n\r\n")
    want = int(headers.get("content-length", "0"))
    while len(body) < want:
        chunk = conn.recv(65536)
        if not chunk:
            break
        body += chunk
    return {"method": method, "path": path, "headers": headers, "body": body.decode("utf-8", "replace"), "raw_len": len(body)}


def main():
    where, replies = sys.argv[1], sys.argv[2:]
    server = socket.socket()
    server.bind(("127.0.0.1", 0))
    server.listen(8)
    port = str(server.getsockname()[1])
    with open(os.path.join(where, "port.new"), "w") as f:
        f.write(port)
    os.rename(os.path.join(where, "port.new"), os.path.join(where, "port"))
    served = 0
    while True:
        conn, _ = server.accept()
        with conn:
            conn.settimeout(20)
            try:
                request = read_request(conn)
                if request is None:
                    continue
                with open(os.path.join(where, "requests"), "a") as f:
                    f.write(json.dumps(request) + "\n")
                reply = replies[min(served, len(replies) - 1)]
                served += 1
                if reply == "drop":
                    continue
                if reply == "hang":
                    conn.settimeout(60)
                    conn.recv(1)
                    continue
                with open(reply, "rb") as f:
                    raw = f.read()
                bearer = request["headers"].get("authorization", "").partition("Bearer ")[2]
                conn.sendall(raw.replace(b"{PORT}", port.encode()).replace(b"{AUTH}", bearer.encode()))
                conn.shutdown(socket.SHUT_WR)
                while conn.recv(65536):
                    pass
            except OSError:
                continue


main()
