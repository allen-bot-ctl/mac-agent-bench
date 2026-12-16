// 用 SuperSky 公开安装包里自带的 agent 循环跑一个任务（运行时加载，不复制源码）
const path = require("path"); const fs = require("fs");
const RES = process.env.SKY_RES; const A = path.join(RES, "app.asar", "dist");
const { runTask } = require(path.join(A, "agent", "loop.js"));
const { DeepSeekProvider } = require(path.join(A, "llm", "deepseek.js"));
const { CuaAdapter } = require(path.join(A, "driver", "cuaAdapter.js"));
const { resolveSdkSpecifier } = require(path.join(A, "driver", "resolve.js"));
(async () => {
  const t0 = Date.now(); const events = []; let result = null; let llmCalls = 0; const usage = [];
  try {
    const sdk = await import(resolveSdkSpecifier({ packaged: true, resourcesPath: RES }));
    const driver = CuaAdapter.create(sdk);
    const settings = { apiKey: process.env.DEEPSEEK_API_KEY, baseUrl: process.env.SKY_BASE, model: process.env.MODEL };
    const llm = new DeepSeekProvider(settings, { fetchImpl: async (u, i) => { llmCalls++; const res = await fetch(u, i); res.clone().json().then((j) => usage.push(j.usage || null)).catch(() => usage.push(null)); return res; } });
    const ctl = new AbortController(); setTimeout(() => ctl.abort("timeout"), Number(process.env.TMO || 170) * 1000);
    const store = { has: () => true, add: () => {}, list: () => [], remove: () => {} };   // 测试机里自动批准所有应用
    const r = await runTask({ task: process.env.TASK, driver, llm, approvals: store, requestApproval: async () => true,
      onEvent: (e) => { events.push(e); if (e.type === "result") result = e.result; },
      signal: ctl.signal, self: { pids: [process.pid], bundleIds: [], names: [] }, platform: process.platform, model: settings.model });
    if (!result && r) result = r;
  } catch (e) { result = { status: "error", reason: String((e && e.stack) || e) }; }
  fs.writeFileSync(process.env.SKY_OUT, JSON.stringify({ wall_ms: Date.now() - t0, llmCalls, usage, result,
    events: events.map((e) => JSON.stringify(e).slice(0, 400)) }, null, 1));
  process.exit(0);
})();
