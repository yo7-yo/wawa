"""Vercel 中转：前端 -> 本函数 -> ModelScope 创空间后端 /translate。

前端发 {"messages": [...], "target_lang": "en"}，
后端返回 {"translated_messages": [...]}，原样透传。
注意：不能转发到后端 /chat——那是器灵聊天接口，不做翻译，
返回的字段前端也认不了，页面就会静默保持中文。
Token 只放 Vercel 环境变量 MODELSCOPE_TOKEN，不进代码、不进前端。
"""
import json
import os
from http.server import BaseHTTPRequestHandler
from urllib import error, request

BACKEND = os.environ.get(
    "WENBO_BACKEND",
    "https://studio-congratulationsyoyo-wawawa.api-inference.modelscope.net",
).rstrip("/")
TOKEN = os.environ.get("MODELSCOPE_TOKEN", "")


def write_json(handler, status, payload):
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Access-Control-Allow-Origin", "*")
    handler.end_headers()
    handler.wfile.write(body)


class handler(BaseHTTPRequestHandler):
    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        write_json(self, 200, {"error": "Server is running. Use POST /api/translate"})

    def do_POST(self):
        if not TOKEN:
            write_json(self, 500, {"error": "服务器未配置 MODELSCOPE_TOKEN"})
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(length) or b"{}")
        except Exception:
            write_json(self, 400, {"error": "无效的 JSON 请求体"})
            return

        payload = json.dumps(
            {"messages": data.get("messages", []),
             "target_lang": data.get("target_lang", "en")},
            ensure_ascii=False,
        ).encode("utf-8")
        req = request.Request(
            f"{BACKEND}/translate",
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {TOKEN}",
            },
            method="POST",
        )
        try:
            with request.urlopen(req, timeout=280) as resp:
                result = json.loads(resp.read().decode("utf-8"))
        except error.HTTPError as e:
            write_json(self, 502, {"error": f"后端返回 {e.code}，稍后再试"})
            return
        except Exception:
            write_json(self, 502, {"error": "后端唤醒中，请等一分钟再试"})
            return

        write_json(self, 200, {
            "translated_messages": result.get("translated_messages", []),
        })
