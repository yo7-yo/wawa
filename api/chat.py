"""Vercel 中转：前端 -> 本函数 -> ModelScope 创空间后端（RAG + LoRA 模型）。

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
        write_json(self, 200, {"answer": "Server is running. Use POST /api/chat"})

    def do_POST(self):
        if not TOKEN:
            write_json(self, 500, {"answer": "服务器未配置 MODELSCOPE_TOKEN"})
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(length) or b"{}")
        except Exception:
            write_json(self, 400, {"answer": "无效的 JSON 请求体"})
            return

        history = data.get("history", [])
        question = ""
        for item in reversed(history):
            if isinstance(item, dict) and item.get("role", "user") == "user":
                question = item.get("content", "")
                break
        if not question:
            question = data.get("question", "")

        payload = json.dumps(
            {"question": question, "role": data.get("role", "storyteller"),
             "history": history[-6:],
             "artifact_name": data.get("artifact_name", "皿方罍"),
             # 前端选的语言必须透传给后端，否则后端永远只回中文
             "language": data.get("language", "zh")},
            ensure_ascii=False,
        ).encode("utf-8")
        req = request.Request(
            f"{BACKEND}/chat",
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
            write_json(self, 502, {"answer": f"后端返回 {e.code}，稍后再试"})
            return
        except Exception:
            write_json(self, 502, {"answer": "后端唤醒中，请等一分钟再问一次"})
            return

        write_json(self, 200, {
            "answer": result.get("answer", "没有返回内容"),
            "sources": result.get("sources", []),
        })
