from pathlib import Path

p = Path("scripts/hybrid7/run-rehearsal.mjs")
text = p.read_text()

needle = 'import { chmodSync, existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";'
repl = 'import { execFileSync } from "node:child_process";\nimport { chmodSync, existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";'
if needle not in text:
    raise SystemExit("import needle missing")
text = text.replace(needle, repl, 1)

old_call = """async function call(providers, compiled, address, circuitId, args) {
  await assertLocalProofServer(providers.proofServerUrl);"""
new_call = """function restartProofServer() {
  log("restarting proof server");
  try { execFileSync("docker", ["restart", "proof-server"], { stdio: "ignore" }); }
  catch { log("proof server restart failed"); }
  const deadline = Date.now() + 120_000;
  while (Date.now() < deadline) {
    try {
      execFileSync("curl", ["-sf", "--max-time", "2", "http://127.0.0.1:6300/version"], { stdio: "ignore" });
      try { log(execFileSync("free", ["-m"], { encoding: "utf8" }).trim().split("\\n").slice(0, 2).join(" | ")); } catch {}
      return;
    } catch {}
    Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, 2000);
  }
  throw new Error("proof server did not return");
}
async function call(providers, compiled, address, circuitId, args) {
  restartProofServer();
  await assertLocalProofServer(providers.proofServerUrl);"""
if old_call not in text:
    raise SystemExit("call needle missing")
text = text.replace(old_call, new_call, 1)

old_app = """const state = await providers.publicDataProvider.queryContractState(address);
  if (!state) return null;
  const view = mod.ledger(state.data);"""
new_app = """const read = await providers.publicDataProvider.queryContractState(address);
  const charged = read?.contractState?.data ?? read?.data ?? null;
  if (!charged) {
    log(`state not ready: ${read ? Object.keys(read).join(",") : "none"}`);
    return null;
  }
  let view;
  try {
    view = mod.ledger(charged);
  } catch (error) {
    log(`state not ready: ${String(error?.message || error).slice(0, 160)}`);
    return null;
  }"""
if old_app not in text:
    raise SystemExit("appOf needle missing")
text = text.replace(old_app, new_app, 1)
old_cursor = "const cursor = view?.accounts?.[0]?.cursor;"
new_cursor = """const cursor = view?.accounts?.[0]?.cursor;
      log(`cursor ${cursor ? cursor.slice(0, 12) : "none"} registered=${view?.accounts?.[0]?.registered ?? false}`);"""
if old_cursor not in text:
    raise SystemExit("cursor needle missing")
text = text.replace(old_cursor, new_cursor, 1)
needle_deadline = """const deadline = Date.now() + 180_000;
    while (Date.now() < deadline) {
      const view = await appOf"""
if needle_deadline not in text:
    raise SystemExit("cursor deadline missing")
text = text.replace(needle_deadline, needle_deadline.replace("180_000", "300_000"), 1)
p.write_text(text)
print("patched")
