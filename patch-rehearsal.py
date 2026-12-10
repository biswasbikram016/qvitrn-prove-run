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
  const deadline = Date.now() + 180_000;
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

old_app = "if (!state) return null;\n  const view = mod.ledger(state.data);"
new_app = """if (!state?.data) return null;
  let view;
  try {
    view = mod.ledger(state.data);
  } catch (error) {
    log(`state not ready: ${String(error?.message || error).slice(0, 160)}`);
    return null;
  }"""
if old_app not in text:
    raise SystemExit("appOf needle missing")
text = text.replace(old_app, new_app, 1)

old_fee = 'log(`fee keys coin ${coinPublicKey.length} enc ${encryptionPublicKey.length}`);\n  return { wallet, keystore, seeds, label: "fee wallet", coinPublicKey, encryptionPublicKey };'
new_fee = 'log(`fee keys coin ${coinPublicKey.length} enc ${encryptionPublicKey.length}`);\n  await wallet.shielded.stop().catch(() => {});\n  log("shielded sync stopped");\n  return { wallet, keystore, seeds, label: "fee wallet", coinPublicKey, encryptionPublicKey };'
if old_fee not in text:
    raise SystemExit("fee needle missing")
text = text.replace(old_fee, new_fee, 1)
text = text.replace("const deadline = Date.now() + 180_000;", "const deadline = Date.now() + 300_000;", 1)
p.write_text(text)
print("patched")
