#!/usr/bin/env python3
"""T26：思考模式下带工具调用的多轮对话，对话历史按我们的发法回传（真实 DeepSeek 接口）。
环境变量：DEEPSEEK_API_KEY（只读，不打印）、THINKING=low|high。第 1 轮模型调工具 → 回结果 → 第 2 轮再调另一个工具 →
中间插一条我们合成的 assistant 工具调用（没有思维链，补空串）→ 第 3 轮给最终答案。全部 200 且最终答案含工具结果才算过。
退出码 0 通过；1 失败（含 400 reasoning_echo）。"""
import json, os, sys, urllib.request, urllib.error
K = os.environ["DEEPSEEK_API_KEY"]; EFFORT = os.environ.get("THINKING", "low")
tools = [{"type": "function", "function": {"name": n, "description": d, "parameters": {"type": "object", "properties": {}}}} for n, d in
         [("get_date", "Get the current date"), ("get_code", "Get the secret code word")]]
def call(msgs):
    body = {"model": "deepseek-flash", "messages": msgs, "tools": tools, "tool_choice": "auto", "stream": False, "thinking": {"type": "enabled"}, "reasoning_effort": EFFORT}
    req = urllib.request.Request("https://api.deepseek.com/chat/completions", data=json.dumps(body).encode(), headers={"content-type": "application/json", "authorization": "Bearer " + K})
    try:
        r = urllib.request.urlopen(req, timeout=120); return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:300]
msgs = [{"role": "user", "content": "先用 get_date 查今天的日期，再用 get_code 取暗号，最后告诉我日期和暗号。每次只调一个工具。"}]
res = {"effort": EFFORT, "turns": []}; ok = True; final = ""
results = {"get_date": "2026-12-16", "get_code": "BLUE-FOX-42"}
for turn in range(1, 5):
    s, j = call(msgs)
    if s != 200:
        res["turns"].append({"turn": turn, "status": s, "error": j}); ok = False; break
    m = j["choices"][0]["message"]; tc = m.get("tool_calls") or []
    res["turns"].append({"turn": turn, "status": s, "reasoning_len": len(m.get("reasoning_content") or ""), "tools": [c["function"]["name"] for c in tc]})
    msgs.append({k: v for k, v in m.items() if k in ("role", "content", "reasoning_content", "tool_calls") and v is not None} | {"content": m.get("content")})
    if not tc:
        final = m.get("content") or ""; break
    for c in tc:
        msgs.append({"role": "tool", "tool_call_id": c["id"], "content": results.get(c["function"]["name"], "?")})
    if turn == 1:  # 合成一条没有思维链的 assistant 工具调用（我们的即时命令/提醒就是这种）：补空串
        msgs.append({"role": "assistant", "content": None, "reasoning_content": "", "tool_calls": [{"id": "syn1", "type": "function", "function": {"name": "get_date", "arguments": "{}"}}]})
        msgs.append({"role": "tool", "tool_call_id": "syn1", "content": results["get_date"]})
res["final_has_date"] = "2026-12-16" in final; res["final_has_code"] = "BLUE-FOX-42" in final
ok = ok and res["final_has_date"] and res["final_has_code"]
res["ok"] = ok
print(json.dumps(res, ensure_ascii=False)); sys.exit(0 if ok else 1)
