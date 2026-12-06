#!/usr/bin/env python3
"""Naive authz plugin used only to show a decode-mismatch bypass.

It reads HostConfig.Memory with exact-case dict lookups (json.loads), unlike the
daemon, which decodes with Go encoding/json (case-insensitive keys, last key wins).
"""
import base64, json, os, re, socketserver
from http.server import BaseHTTPRequestHandler

SOCK = "/run/docker/plugins/ratchet.sock"

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, obj):
        b = json.dumps(obj).encode()
        self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        if self.path == "/Plugin.Activate":
            return self._send({"Implements": ["authz"]})
        if self.path == "/AuthZPlugin.AuthZReq" and req.get("RequestMethod") == "POST" \
                and re.search(r"/containers/create$", req.get("RequestUri", "").split("?")[0]):
            body = json.loads(base64.b64decode(req.get("RequestBody") or b"e30=") or b"{}")
            mem = (body.get("HostConfig") or {}).get("Memory", 0)
            if not mem or mem <= 0:
                return self._send({"Allow": False, "Msg": "naive: memory limit required"})
        return self._send({"Allow": True})

class S(socketserver.ThreadingMixIn, socketserver.UnixStreamServer):
    def get_request(self):
        r, _ = super().get_request(); return r, ["local", 0]

if os.path.exists(SOCK): os.remove(SOCK)
S(SOCK, H).serve_forever()
