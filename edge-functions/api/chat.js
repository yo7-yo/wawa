// EdgeOne Makers 中转：前端 -> 本函数 -> ModelScope 创空间后端
// Token 只放 EdgeOne 环境变量 MODELSCOPE_TOKEN，不进代码、不进前端。
const BACKEND = "https://studio-congratulationsyoyo-wawawa.api-inference.modelscope.net";

function json(status, payload) {
  return new Response(JSON.stringify(payload), {
    status,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      "Access-Control-Allow-Origin": "*",
    },
  });
}

export function onRequestOptions() {
  return new Response(null, {
    status: 204,
    headers: {
      "Access-Control-Allow-Origin": "*",
      "Access-Control-Allow-Methods": "POST, OPTIONS",
      "Access-Control-Allow-Headers": "Content-Type",
    },
  });
}

export function onRequestGet() {
  return json(200, { answer: "Server is running. Use POST /api/chat" });
}

export async function onRequestPost(context) {
  const token = context.env && context.env.MODELSCOPE_TOKEN;
  if (!token) return json(500, { answer: "服务器未配置 MODELSCOPE_TOKEN" });

  let data;
  try {
    data = await context.request.json();
  } catch (e) {
    return json(400, { answer: "无效的 JSON 请求体" });
  }

  const history = Array.isArray(data.history) ? data.history : [];
  let question = "";
  for (let i = history.length - 1; i >= 0; i--) {
    const item = history[i];
    if (item && (item.role || "user") === "user") { question = item.content || ""; break; }
  }
  if (!question) question = data.question || "";

  let resp;
  try {
    resp = await fetch(BACKEND + "/chat", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Authorization": "Bearer " + token,
      },
      body: JSON.stringify({
        question,
        role: data.role || "storyteller",
        history: history.slice(-6),
        artifact_name: data.artifact_name || "皿方罍",
        // 前端选的语言必须透传给后端，否则后端永远只回中文
        language: data.language || "zh",
      }),
    });
  } catch (e) {
    return json(502, { answer: "后端唤醒中，请等一分钟再问一次" });
  }

  if (!resp.ok) return json(502, { answer: "后端返回 " + resp.status + "，稍后再试" });

  const result = await resp.json();
  return json(200, {
    answer: result.answer || "没有返回内容",
    sources: result.sources || [],
  });
}
