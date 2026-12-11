from pathlib import Path

p = Path("scripts/hybrid7/run-rehearsal.mjs")
text = p.read_text()

needle = 'import { chmodSync, existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";'
repl = 'import { execFileSync } from "node:child_process";\nimport { chmodSync, existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";'
if needle not in text:
    raise SystemExit("import needle missing")
text = text.replace(needle, repl, 1)

old_call = """async function call(providers, compiled, address, circuitId, args) {
  await assertLocalProofServer(providers.proofServerUrl);
  return idOf(await submitCallTx(providers, {
    compiledContract: compiled,
    contractAddress: address,
    privateStateId: "hybrid7",
    circuitId,
    args,
  }));
}"""
new_call = """function proofServerUp() {
  try {
    execFileSync("curl", ["-sf", "--max-time", "2", "http://127.0.0.1:6300/version"], { stdio: "ignore" });
    return true;
  } catch {
    return false;
  }
}
function restartProofServer() {
  if (proofServerUp()) return;
  log("restarting proof server");
  try { execFileSync("docker", ["restart", "proof-server"], { stdio: "ignore" }); }
  catch { log("proof server restart failed"); }
  const deadline = Date.now() + 120_000;
  let stable = 0;
  while (Date.now() < deadline) {
    if (proofServerUp()) stable += 1;
    else stable = 0;
    if (stable >= 3) return;
    Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, 1500);
  }
  throw new Error("proof server did not return");
}
function transientText(error) {
  return safeError(error, secrets);
}
function isTransient(text) {
  return /temporarily unavailable|service unavailable|503|502|504|429|wallet\\.other|fetch failed|econn|socket|timed out|timeout|proof server|did not return/i.test(text);
}
async function call(providers, compiled, address, circuitId, args) {
  let last = "call failed";
  for (let attempt = 1; attempt <= 6; attempt += 1) {
    try {
      restartProofServer();
      await assertLocalProofServer(providers.proofServerUrl);
      return idOf(await submitCallTx(providers, {
        compiledContract: compiled,
        contractAddress: address,
        privateStateId: "hybrid7",
        circuitId,
        args,
      }));
    } catch (error) {
      last = transientText(error);
      log(`call ${circuitId} attempt ${attempt}: ${last.slice(0, 240)}`);
      if (!isTransient(last) || attempt === 6) throw error;
      await sleep(20_000);
    }
  }
  throw new Error(last.slice(0, 400));
}"""
if old_call not in text:
    raise SystemExit("call needle missing")
text = text.replace(old_call, new_call, 1)

old_send = """  const adopted = handle.wallet.adoptTransaction(unbound.serialize(), "Unbound");
  const recipe = await handle.wallet.balanceUnboundTransaction(adopted, { ttl: new Date(Date.now() + 3600_000) });
  const signed = await handle.wallet.signRecipe(recipe, (data) => handle.keystore.signDataAsync(data));
  const finalized = await handle.wallet.finalizeRecipe(signed);
  return idOf(await handle.wallet.submitTransaction(handle.wallet.adoptTransaction(finalized.serialize(), "Finalized")));
}"""
new_send = """  let last = "maintenance failed";
  for (let attempt = 1; attempt <= 8; attempt += 1) {
    try {
      const adopted = handle.wallet.adoptTransaction(unbound.serialize(), "Unbound");
      const recipe = await handle.wallet.balanceUnboundTransaction(adopted, { ttl: new Date(Date.now() + 3600_000) });
      const signed = await handle.wallet.signRecipe(recipe, (data) => handle.keystore.signDataAsync(data));
      const finalized = await handle.wallet.finalizeRecipe(signed);
      return idOf(await handle.wallet.submitTransaction(handle.wallet.adoptTransaction(finalized.serialize(), "Finalized")));
    } catch (error) {
      last = safeError(error, secrets);
      log(`maintenance attempt ${attempt}: ${last.slice(0, 200)}`);
      if (!/temporarily unavailable|503|502|504|429|fetch failed|econn|socket|timed out/i.test(last) || attempt === 8) throw error;
      await sleep(20_000);
    }
  }
  throw new Error(last.slice(0, 400));
}"""
if old_send not in text:
    raise SystemExit("sendMaintenance needle missing")
text = text.replace(old_send, new_send, 1)

old_app = """async function appOf(providers, mod, address, accounts) {
  const state = await providers.publicDataProvider.queryContractState(address);
  if (!state) return null;
  const view = mod.ledger(state.data);"""
new_app = """async function appOf(providers, mod, address, accounts) {
  const read = await providers.publicDataProvider.queryContractState(address);
  if (!read?.contractState?.deserialize) {
    log(`state not ready: ${read ? Object.keys(read).join(",") : "none"} era=${read?.contractState?.era ?? "none"}`);
    return null;
  }
  let view;
  try {
    const runtime = await import("@midnight-ntwrk/compact-runtime");
    const decoded = read.contractState.deserialize({ v9: runtime.ContractState });
    view = mod.ledger(decoded.data);
    log(`state decoded era=${read.contractState.era ?? "?"}`);
  } catch (error) {
    log(`state decode failed: ${String(error?.message || error).slice(0, 240)}`);
    return null;
  }"""
if old_app not in text:
    raise SystemExit("appOf needle missing")
text = text.replace(old_app, new_app, 1)
old_cursor = "const cursor = view?.accounts?.[0]?.cursor;"
new_cursor = """const cursor = view?.accounts?.[0]?.cursor;
      log(`cursor ${cursor ? cursor.slice(0, 12) : "none"} registered=${view?.accounts?.[0]?.registered ?? false} bal=${view?.accounts?.[0]?.balance ?? "?"}`);"""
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

m = Path("scripts/tester/midnight.mjs")
mt = m.read_text()
old_bal = """    balanceTx: async (tx, ttl) => {
      const adopted = handle.wallet.adoptTransaction(tx.serialize(), "Unbound");
      const recipe = await handle.wallet.balanceUnboundTransaction(adopted, { ttl: ttl ?? new Date(Date.now() + 3600_000) });
      return (await finalizeRecipe(handle, recipe)).serialize();
    },"""
new_bal = """    balanceTx: async (tx, ttl) => {
      let last = "balance failed";
      for (let attempt = 1; attempt <= 8; attempt += 1) {
        try {
          const adopted = handle.wallet.adoptTransaction(tx.serialize(), "Unbound");
          const recipe = await handle.wallet.balanceUnboundTransaction(adopted, { ttl: ttl ?? new Date(Date.now() + 3600_000) });
          return (await finalizeRecipe(handle, recipe)).serialize();
        } catch (error) {
          const cause = error?.cause;
          last = `${error?.message || error} ${cause?.message || ""} ${cause?.cause?.message || ""}`;
          if (!/temporarily unavailable|503|502|504|429|fetch failed|econn|socket|timed out/i.test(last) || attempt === 8) throw error;
          console.log(`balanceTx attempt ${attempt} retry`);
          await sleep(20_000);
        }
      }
      throw new Error(String(last).slice(0, 400));
    },"""
if old_bal not in mt:
    raise SystemExit("balanceTx needle missing")
mt = mt.replace(old_bal, new_bal, 1)
old_sub = """    return handle.wallet.submitTransaction(handle.wallet.adoptTransaction(tx.serialize(), "Finalized"));"""
new_sub = """    let last = "submit failed";
    for (let attempt = 1; attempt <= 8; attempt += 1) {
      try {
        return await handle.wallet.submitTransaction(handle.wallet.adoptTransaction(tx.serialize(), "Finalized"));
      } catch (error) {
        const cause = error?.cause;
        last = `${error?.message || error} ${cause?.message || ""} ${cause?.cause?.message || ""}`;
        if (!/temporarily unavailable|503|502|504|429|fetch failed|econn|socket|timed out/i.test(last) || attempt === 8) throw error;
        console.log(`submit attempt ${attempt} retry`);
        await sleep(20_000);
      }
    }
    throw new Error(String(last).slice(0, 400));"""
if old_sub not in mt:
    raise SystemExit("submit needle missing")
mt = mt.replace(old_sub, new_sub, 1)
m.write_text(mt)

a = Path("scripts/tester/authority.mjs")
at = a.read_text()
old_auth = """export async function authorityOf(indexer, address, fetchImpl = fetch) {
  const res = await fetchImpl(indexer, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      query: "query($a: HexEncoded!){ contract(address:$a){ maintenanceAuthority { threshold counter committee { kind key } } } }",
      variables: { a: address },
    }),
  });
  const body = await res.json();
  return body.data?.contract?.maintenanceAuthority ?? null;
}"""
new_auth = """export async function authorityOf(indexer, address, fetchImpl = fetch) {
  let last = "indexer unavailable";
  for (let attempt = 1; attempt <= 8; attempt += 1) {
    try {
      const res = await fetchImpl(indexer, {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({
          query: "query($a: HexEncoded!){ contract(address:$a){ maintenanceAuthority { threshold counter committee { kind key } } } }",
          variables: { a: address },
        }),
      });
      if (!res.ok) throw new Error(`indexer HTTP ${res.status}`);
      const body = await res.json();
      if (body.errors?.length) throw new Error(String(body.errors[0]?.message || "indexer error"));
      return body.data?.contract?.maintenanceAuthority ?? null;
    } catch (error) {
      last = String(error?.message || error);
      if (!/503|502|504|429|unavailable|fetch failed|econn|timeout/i.test(last) || attempt === 8) throw error;
      await sleep(10_000);
    }
  }
  throw new Error(last);
}"""
if old_auth not in at:
    raise SystemExit("authority needle missing")
a.write_text(at.replace(old_auth, new_auth, 1))

# A second wallet on the same fee seed spends the same DUST coin. Node 2.1
# reports that as custom error 196. Wait, then submit the unproven deploy
# again so the wallet can pick a coin that is still unspent.
rt = p.read_text()
old_deploy = "    const submitted = await submitTxAsync(providers, { unprovenTx: made.private.unprovenTx });"
new_deploy = """    let submitted;
    let deployLast = "deploy failed";
    for (let attempt = 1; attempt <= 8; attempt += 1) {
      try {
        submitted = await submitTxAsync(providers, { unprovenTx: made.private.unprovenTx });
        break;
      } catch (error) {
        deployLast = safeError(error, secrets);
        log(`deploy attempt ${attempt}: ${deployLast.slice(0, 240)}`);
        if (!/custom error: 196|dustdoublespend/i.test(deployLast) || attempt === 8) throw error;
        await sleep(120_000);
      }
    }
    if (!submitted) throw new Error(deployLast.slice(0, 400));"""
if old_deploy not in rt:
    if "custom error: 196" not in rt:
        raise SystemExit("deploy needle missing")
else:
    p.write_text(rt.replace(old_deploy, new_deploy))

# wallet.stop() can keep the node process alive after the record is written.
# Bound it so the job uploads the artifact and exits.
rt = p.read_text()
old_stop = """  log(`rehearsal pass ${address}`);
  await fee.wallet.stop().catch(() => {});
"""
new_stop = """  log(`rehearsal pass ${address}`);
  await Promise.race([fee.wallet.stop().catch(() => {}), sleep(15_000)]);
  process.exit(0);
"""
if old_stop not in rt:
    if "process.exit(0)" not in rt:
        raise SystemExit("stop needle missing")
else:
    p.write_text(rt.replace(old_stop, new_stop, 1))
print("patched")
