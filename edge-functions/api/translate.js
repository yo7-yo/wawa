// EdgeOne Makers 中转：前端 -> 本函数 -> ModelScope 创空间后端 /translate
// 前端发 {"messages": [...], "target_lang": "en"}，
// 后端返回 {"translated_messages": [...]}，原样透传。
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
  return json(200, { error: "Server is running. Use POST /api/translate" });
}

export async function onRequestPost(context) {
  const token = context.env && context.env.MODELSCOPE_TOKEN;
  if (!token) return json(500, { error: "服务器未配置 MODELSCOPE_TOKEN" });

  let data;
  try {
    data = await context.request.json();
  } catch (e) {
    return json(400, { error: "无效的 JSON 请求体" });
  }

  let resp;
  try {
    resp = await fetch(BACKEND + "/translate", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Authorization": "Bearer " + token,
      },
      body: JSON.stringify({
        messages: Array.isArray(data.messages) ? data.messages : [],
        target_lang: data.target_lang || "en",
      }),
    });
  } catch (e) {
    return json(502, { error: "后端唤醒中，请等一分钟再试" });
  }

  if (!resp.ok) return json(502, { error: "后端返回 " + resp.status + "，稍后再试" });

  const result = await resp.json();
  return json(200, {
    translated_messages: result.translated_messages || [],
  });
}
