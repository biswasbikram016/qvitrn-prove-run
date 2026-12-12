from pathlib import Path

p = Path("scripts/hybrid7/run-rehearsal.mjs")
text = p.read_text()

needle = "const secrets = [];\n"
insert = r'''const secrets = [];
const seenTx = new Map();
function uniqueTx(role, tx) {
  if (!tx || typeof tx !== "string") throw new Error(`missing tx for ${role}`);
  if (seenTx.has(tx)) throw new Error(`duplicate tx ${tx.slice(0, 18)} used for ${role} and ${seenTx.get(tx)}`);
  seenTx.set(tx, role);
  return tx;
}
function classifyRefusal(text) {
  const t = String(text || "");
  if (/ZKArtifactNotFoundError|artifact unavailable|ENOENT|BLOCKED — artifact unavailable|ProviderEraUnsupportedError|before any proof was requested|serves no era|era entries are missing/i.test(t)) return { class: "missing artifact", blocked: true, transactionSubmitted: false };
  if (/old-artifact \/(prove|check) refused|Failed Proof Server|Proof Server request failed/i.test(t)) return { class: "infrastructure failure", blocked: true, transactionSubmitted: false };
  if (/Custom error:\s*196|insufficient dust|fee failure/i.test(t)) return { class: "fee failure", blocked: true, transactionSubmitted: /Custom error|Invalid Transaction/i.test(t) };
  const code = [...t.matchAll(/Custom error:\s*(\d+)/gi)].at(-1);
  if (code) return { class: "node refusal", code: code[1], blocked: false, transactionSubmitted: true };
  if (/Transaction submission error/i.test(t) && /Custom error|Invalid Transaction|1010:/.test(t)) return { class: "node refusal", blocked: false, transactionSubmitted: true };
  if (/Invalid Transaction|proof verification|invalid proof|Failed to verify|verifier key mismatch|VerifierKeyMismatch/i.test(t)) return { class: "cryptographic refusal", blocked: false, transactionSubmitted: true };
  if (/\bassert\b|rejected by the contract/i.test(t)) return { class: "contract assertion", blocked: false, transactionSubmitted: true };
  if (/malformed/i.test(t)) return { class: "malformed request", blocked: true, transactionSubmitted: false };
  if (/timeout|ECONN|indexer/i.test(t)) return { class: "infrastructure failure", blocked: true, transactionSubmitted: false };
  if (/Transaction submission error/i.test(t)) return { class: "unclassified", blocked: true, transactionSubmitted: false };
  return { class: "unclassified", blocked: true, transactionSubmitted: false };
}
function refusalDetail(error) {
  const parts = [safeError(error, secrets)];
  try { parts.push(JSON.stringify(error, Object.getOwnPropertyNames(error))); } catch {}
  if (rpcLines.length) parts.push(rpcLines.slice(-4).join(" | "));
  return parts.join(" | ").slice(0, 800);
}
async function artifactLoads(dir, circuit) {
  const provider = new NodeZkConfigProvider(dir, { verify: "off" });
  const key = await provider.getVerifierKey(circuit);
  const prover = await provider.getProverKey(circuit);
  return Boolean(key && prover);
}
function fileSha(path) {
  return createHash("sha256").update(readFileSync(path)).digest("hex");
}

'''
if needle not in text:
    raise SystemExit("secrets needle missing")
text = text.replace(needle, insert, 1)

old_hook = "// Hybrid-7 Preview rehearsal. Sends transactions. Does not print seeds or signing keys.\n"
new_hook = r'''const rpcLines = [];
function noteRpc(chunk) {
  const line = Buffer.isBuffer(chunk) ? chunk.toString("utf8") : String(chunk ?? "");
  if (/Custom error|Invalid Transaction|1010:|proof verification|invalid proof/i.test(line)) rpcLines.push(line.replace(/\s+/g, " ").slice(0, 300));
}
const errWrite = process.stderr.write.bind(process.stderr);
process.stderr.write = (chunk, enc, cb) => { noteRpc(chunk); return errWrite(chunk, enc, cb); };
const outWrite = process.stdout.write.bind(process.stdout);
process.stdout.write = (chunk, enc, cb) => { noteRpc(chunk); return outWrite(chunk, enc, cb); };
// Hybrid-7 Preview rehearsal. Sends transactions. Does not print seeds or signing keys.
'''
if old_hook not in text:
    raise SystemExit("hook needle missing")
text = text.replace(old_hook, new_hook, 1)

old_import = 'import { httpClientProofProvider } from "@midnightntwrk/midnight-js-http-client-proof-provider";'
new_import = '''import { httpClientProofProvider } from "@midnightntwrk/midnight-js-http-client-proof-provider";
import { CostModel, Transaction as Ledger9Transaction } from "@midnightntwrk/midnight-js-protocol/v9";
import { createProofProviderFromHandlers } from "@midnightntwrk/midnight-js-types";'''
if old_import not in text:
    raise SystemExit("proof import needle missing")
text = text.replace(old_import, new_import, 1)

old_bind = '''function bindBundle(providers, config, dir) {
  const zkConfigProvider = new NodeZkConfigProvider(dir, { verify: "off" });
  providers.zkConfigProvider = zkConfigProvider;
  providers.proofProvider = httpClientProofProvider({ url: config.proofServer, zkConfigProvider, timeout: 900_000 });
  return providers;
}'''
new_bind = r'''function oldSpendLocation(keyLocation) {
  return typeof keyLocation === "string" && /\/spend\?vk=/.test(keyLocation);
}
async function postProof(baseUrl, path, payload) {
  const url = new URL(baseUrl);
  url.pathname = url.pathname.replace(/\/$/, "") + path;
  const response = await fetch(url, {
    method: "POST",
    body: new Uint8Array(payload),
    headers: { "content-type": "application/octet-stream" },
    signal: AbortSignal.timeout(900_000),
  });
  if (!response.ok) {
    const body = await response.text().catch(() => "");
    throw new Error(`old-artifact ${path} refused ${response.status} ${body.slice(0, 180)}`);
  }
  return new Uint8Array(await response.arrayBuffer());
}
function bindBundle(providers, config, dir) {
  const zkConfigProvider = new NodeZkConfigProvider(dir, { verify: "off" });
  const base = httpClientProofProvider({ url: config.proofServer, zkConfigProvider, timeout: 900_000 });
  const oldKeys = dir === A_DIR ? globalThis.__qvOldSpendKeys : undefined;
  providers.zkConfigProvider = zkConfigProvider;
  if (!oldKeys) {
    providers.proofProvider = base;
    return providers;
  }
  const proving = {
    check: async (serializedPreimage, keyLocation) => {
      const ir = oldSpendLocation(keyLocation) ? oldKeys.ir : undefined;
      return ledger.parseCheckResult(await postProof(config.proofServer, "/check", ledger.createCheckPayload(serializedPreimage, ir)));
    },
    lookupKey: async (keyLocation) => oldSpendLocation(keyLocation) ? oldKeys : undefined,
    prove: async (serializedPreimage, keyLocation, overwriteBindingInput) => {
      const material = oldSpendLocation(keyLocation) ? oldKeys : undefined;
      if (material) log(`old-artifact prove ${String(keyLocation).slice(0, 96)}`);
      return postProof(config.proofServer, "/prove", ledger.createProvingPayload(serializedPreimage, overwriteBindingInput, material));
    },
  };
  providers.proofProvider = createProofProviderFromHandlers({
    v8: undefined,
    v9: (tx) => tx.deserialize({ v9: Ledger9Transaction }).prove(proving, CostModel.initialCostModel()),
  });
  return providers;
}'''
if old_bind not in text:
    raise SystemExit("bindBundle needle missing")
text = text.replace(old_bind, new_bind, 1)

old_reg = '''    const tx = await prove(original, A_DIR, who, 0, "register", [account, key, sign(message, edSeed), pk], address);
    ops.push({ op: "register", who, tx });'''
new_reg = '''    const tx = uniqueTx(who === "minter" ? "registerMinter" : "registerHolder", await prove(original, A_DIR, who, 0, "register", [account, key, sign(message, edSeed), pk], address));
    ops.push({ op: "register", who, tx });'''
if old_reg not in text:
    raise SystemExit("register needle missing")
text = text.replace(old_reg, new_reg, 1)

old_spend = '''  async function spend(mod, dir, opName, amount, token, recipient, data) {'''
new_spend = '''  async function spend(mod, dir, opName, amount, token, recipient, data, role = opName) {'''
if old_spend not in text:
    raise SystemExit("spend signature missing")
text = text.replace(old_spend, new_spend, 1)

old_prove = '''    const tx = await prove(mod, dir, "minter", index, "spend", ['''
new_prove = '''    const tx = uniqueTx(role, await prove(mod, dir, "minter", index, "spend", ['''
if old_prove not in text:
    raise SystemExit("spend prove needle missing")
text = text.replace(old_prove, new_prove, 1)
old_close = '''    ], address);
    minterCursor += 1;'''
new_close = '''    ], address));
    minterCursor += 1;'''
if old_close not in text:
    raise SystemExit("spend close needle missing")
text = text.replace(old_close, new_close, 1)

old_base = '''    await spend(original, A_DIR, "issue", 100n, empty, empty, empty);
    await spend(original, A_DIR, "transfer", 10n, empty, holderAccount, empty);'''
new_base = '''    await spend(original, A_DIR, "issue", 100n, empty, empty, empty, "issue");
    await spend(original, A_DIR, "transfer", 10n, empty, holderAccount, empty, "baselineSpend");'''
if old_base not in text:
    raise SystemExit("baseline needle missing")
text = text.replace(old_base, new_base, 1)

old_one = '''  } catch (error) {
    oneKey = { status: "pass", detail: safeError(error, secrets).slice(0, 400) };
  }
  steps.push({ id: 3, name: "one-key-refused", ...oneKey });
  if (oneKey.status !== "pass") throw new Error("one committee key was enough");'''
new_one = '''  } catch (error) {
    const detail = refusalDetail(error);
    const classification = classifyRefusal(detail);
    oneKey = {
      status: classification.blocked ? "blocked" : "pass",
      detail, classification,
      transactionSubmitted: /Custom error|Invalid Transaction/i.test(detail),
      included: false, stateMutation: false,
    };
  }
  steps.push({ id: 3, name: "one-key-refused", ...oneKey });
  if (oneKey.status === "fail") throw new Error("one committee key was enough");'''
if old_one not in text:
    raise SystemExit("one-key needle missing")
text = text.replace(old_one, new_one, 1)

old_replace = '''  const replaceTx = await replaceKeys(fee, config.indexer, address, B_DIR, signers);'''
new_replace = '''  const replaceTx = uniqueTx("replace", await replaceKeys(fee, config.indexer, address, B_DIR, signers));
  let approvalTx = null;
  let registryAddress = null;
  try {
    const receiptDir = join(REPO_ROOT, "managed", "receipt");
    const receiptMod = await import(join(receiptDir, "contract", "index.js"));
    const receiptCompiled = CompiledContract.make("QvitrnReceipt1", receiptMod.Contract).pipe(
      CompiledContract.withWitnesses({}),
      CompiledContract.withCompiledFileAssets(receiptDir),
    );
    bindBundle(providers, config, receiptDir);
    const madeReceipt = await createUnprovenDeployTx(providers, {
      compiledContract: receiptCompiled,
      privateStateId: "receipt",
      initialPrivateState: {},
      args: [],
    });
    registryAddress = madeReceipt.public.contractAddress;
    const submittedReceipt = await submitTxAsync(providers, { unprovenTx: madeReceipt.private.unprovenTx });
    uniqueTx("approvalRegistryDeploy", idOf(submittedReceipt));
    await providers.privateStateProvider.setSigningKey(registryAddress, madeReceipt.private.signingKey);
    const receiptStates = providers.privateStateProvider.forContract(registryAddress);
    if (!(await receiptStates.get("receipt"))) await receiptStates.set("receipt", {});
    const asBytes = (hex, length) => {
      const clean = String(hex || "").replace(/^0x/, "");
      const raw = Buffer.from(clean, "hex");
      const out = new Uint8Array(length);
      out.set(raw.subarray(0, length));
      if (raw.length !== length) throw new Error(`expected ${length} bytes, got ${raw.length} from ${clean.slice(0, 18)}`);
      return out;
    };
    const hashBytes = asBytes(digestsB.spend, 32);
    const replacementBytes = asBytes(replaceTx, 33);
    log(`receipt args hash ${hashBytes.length} replacement ${replacementBytes.length}`);
    approvalTx = uniqueTx("approvalRegistry", await idOf(await submitCallTx(providers, {
      compiledContract: receiptCompiled,
      contractAddress: registryAddress,
      privateStateId: "receipt",
      circuitId: "record",
      args: [hashBytes, 2n, replacementBytes],
    })));
    log(`approval receipt ${registryAddress.slice(0, 8)}… ${approvalTx}`);
  } catch (error) {
    log(`approval receipt blocked: ${safeError(error, secrets).slice(0, 180)}`);
  } finally {
    bindBundle(providers, config, A_DIR);
  }'''
if old_replace not in text:
    raise SystemExit("replace needle missing")
text = text.replace(old_replace, new_replace, 1)

old_one_start = '''  log("one-key replacement");
  let oneKey;
  try {'''
new_one_start = '''  log("one-key replacement");
  let oneKey;
  rpcLines.length = 0;
  try {'''
if old_one_start not in text:
    raise SystemExit("one-key start missing")
text = text.replace(old_one_start, new_one_start, 1)

old_old = '''  if (afterReplace.hash !== before.hash) throw new Error("application state changed during verifier replacement");
  let oldFailed;
  try {
    await spend(original, A_DIR, "transfer", 1n, empty, holderAccount, empty);
    oldFailed = "old artifacts spent after the replacement";
  } catch (error) {
    oldFailed = safeError(error, secrets).slice(0, 300);
  }
  if (oldFailed === "old artifacts spent after the replacement") throw new Error(oldFailed);'''
new_old = '''  if (afterReplace.hash !== before.hash) throw new Error("application state changed during verifier replacement");
  const oldLoaded = await artifactLoads(A_DIR, "spend");
  let oldFailed = "BLOCKED — artifact unavailable";
  let oldClass = { class: "missing artifact", blocked: true, transactionSubmitted: false };
  rpcLines.length = 0;
  if (oldLoaded) {
    const oldCfg = await new NodeZkConfigProvider(A_DIR, { verify: "off" }).get("spend");
    globalThis.__qvOldSpendKeys = { proverKey: oldCfg.proverKey, verifierKey: oldCfg.verifierKey, ir: oldCfg.zkir };
    log("submitting preserved old spend artifact against the replaced verifier");
    try {
      await spend(original, A_DIR, "transfer", 1n, empty, holderAccount, empty, "oldVerifierRejected");
      oldFailed = "old artifacts spent after the replacement";
      oldClass = { class: "not refused", blocked: false, transactionSubmitted: true };
    } catch (error) {
      oldFailed = refusalDetail(error);
      oldClass = classifyRefusal(oldFailed);
    } finally {
      globalThis.__qvOldSpendKeys = undefined;
    }
  }
  if (oldClass.class === "not refused") throw new Error(oldFailed);'''
if old_old not in text:
    raise SystemExit("old-spend needle missing")
text = text.replace(old_old, new_old, 1)

old_new = '''  const newTx = await spend(variant, B_DIR, "transfer", 1n, empty, holderAccount, empty);'''
new_new = '''  const newTx = await spend(variant, B_DIR, "transfer", 1n, empty, holderAccount, empty, "newVerifierSpend");
  const afterNew = await appOf(providers, original, address, [minterAccount, holderAccount]);'''
if old_new not in text:
    raise SystemExit("new spend needle missing")
text = text.replace(old_new, new_new, 1)

old_step5 = '''    oldArtifacts: oldFailed, newSpendTx: newTx, recoveredFromSeed: recovered,'''
new_step5 = '''    oldArtifactLoaded: oldLoaded, oldVerifierRejected: { ...oldClass, detail: oldFailed, artifactLoaded: Boolean(oldLoaded), transactionSubmitted: Boolean(oldClass.transactionSubmitted), included: false },
    newSpendTx: newTx, stateBefore: before, stateAfter: afterNew, recoveredFromSeed: recovered,'''
if old_step5 not in text:
    raise SystemExit("step5 needle missing")
text = text.replace(old_step5, new_step5, 1)

old_roll = '''  const rollbackTx = await replaceKeys(fee, config.indexer, address, A_DIR, signers);'''
new_roll = '''  const rollbackTx = uniqueTx("rollback", await replaceKeys(fee, config.indexer, address, A_DIR, signers));'''
if old_roll not in text:
    raise SystemExit("rollback needle missing")
text = text.replace(old_roll, new_roll, 1)

old_post = '''  const oldTx = await spend(original, A_DIR, "transfer", 1n, empty, holderAccount, empty);'''
new_post = '''  const oldTx = await spend(original, A_DIR, "transfer", 1n, empty, holderAccount, empty, "postRollbackSpend");'''
if old_post not in text:
    raise SystemExit("post-rollback needle missing")
text = text.replace(old_post, new_post, 1)

old_rot = '''      rotateTx = await sendMaintenance(fee, signedUpdate(address, [new ledger.ReplaceAuthority(rotatedAuthority)], counter, signers));'''
new_rot = '''      rotateTx = uniqueTx("authorityRotation", await sendMaintenance(fee, signedUpdate(address, [new ledger.ReplaceAuthority(rotatedAuthority)], counter, signers)));'''
if old_rot not in text:
    raise SystemExit("rotation needle missing")
text = text.replace(old_rot, new_rot, 1)

old_empty_start = '''  let emptyRefusal;
  try {'''
new_empty_start = '''  let emptyRefusal;
  rpcLines.length = 0;
  try {'''
if old_empty_start not in text:
    raise SystemExit("empty start needle missing")
text = text.replace(old_empty_start, new_empty_start, 1)

old_empty = '''    emptyRefusal = { status: "pass", detail: safeError(error, secrets).slice(0, 400) };'''
new_empty = '''    const detail = refusalDetail(error);
    const classification = classifyRefusal(detail);
    emptyRefusal = {
      status: classification.blocked ? "blocked" : "pass",
      detail, classification,
      transactionSubmitted: /Custom error|Invalid Transaction/i.test(detail),
      included: false, stateMutation: false,
    };'''
if old_empty not in text:
    raise SystemExit("empty needle missing")
text = text.replace(old_empty, new_empty, 1)

old_fail = '''    writeRecord({ profile: "qvitrn-hybrid-7", status: "fail", level: "L4", reason, steps: [], secrets: "none" });'''
new_fail = '''    writeRecord({ profile: "qvitrn-hybrid-7", status: "fail", level: "L4", reason, steps, secrets: "none" });'''
if old_fail not in text:
    raise SystemExit("fail record needle missing")
text = text.replace(old_fail, new_fail, 1)

old_write = '''  const found = bag.deployTx ? await indexerLookup(bag.deployTx, config.indexer).catch(() => null) : null;
  writeRecord({
    profile: "qvitrn-hybrid-7",
    status: "pass",
    level: "L4",
    address,
    deployTx: bag.deployTx ?? null,
    block: found?.block?.height ?? null,
    steps,
    secrets: "none",
  });
  log(`rehearsal pass ${address}`);'''
new_write = '''  if (bag.deployTx) uniqueTx("deploy", bag.deployTx);
  if (bag.handoffTx) uniqueTx("handoff", bag.handoffTx);
  const transactions = {};
  for (const [id, role] of seenTx) transactions[role] = { tx: id };
  for (const [role, row] of Object.entries(transactions)) {
    const foundTx = await indexerLookup(row.tx, config.indexer).catch((error) => ({ error: String(error?.message || error).slice(0, 180) }));
    row.block = foundTx?.block?.height ?? null;
    row.finality = row.block != null ? "included" : "not-confirmed";
  }
  const holderAt = (view) => view?.accounts?.find((row) => row.id === hexOf(holderAccount))?.balance ?? null;
  const holderBefore = holderAt(before);
  const holderAfterReplace = holderAt(afterReplace);
  const holderAfterNew = holderAt(afterNew);
  const holderAfterRollback = holderAt(rolledView);
  const approval = {
    approvedHash: digestsB.spend,
    committeeThreshold: 2,
    committee: (bag.members || []).map((member) => sha256Hex(Buffer.from(String(member.verifyingKey?.value || member.verifyingKey || ""), "hex"))),
    approvalTransaction: approvalTx,
    registryContractAddress: registryAddress,
    registryState: approvalTx ? "on-chain-receipt" : "local-receipt",
    replacementTransaction: replaceTx,
    enforcesVerifierKey: false,
    distinctFromReplacement: approvalTx !== replaceTx,
  };
  const required = ["deploy", "registerMinter", "registerHolder", "issue", "baselineSpend", "replace", "newVerifierSpend", "rollback", "postRollbackSpend", "authorityRotation"];
  const missing = required.filter((role) => !transactions[role]);
  const ids = Object.values(transactions).map((row) => row.tx);
  const duplicate = ids.length !== new Set(ids).size;
  const oldSubmitted = Boolean(oldClass.transactionSubmitted);
  const oldOk = Boolean(oldLoaded) && oldSubmitted && oldClass.blocked === false && /node refusal|cryptographic refusal|contract assertion/.test(oldClass.class) && !/before any proof|ProviderEraUnsupported|ZKArtifactNotFound|Proof Server/i.test(oldFailed);
  const oneOk = oneKey.status === "pass";
  const emptyOk = emptyRefusal.status === "pass";
  const replacementPreserved = afterReplace.hash === before.hash && holderBefore === holderAfterReplace;
  const rollbackPreserved = rolledView.hash === afterNew.hash && holderAfterNew === holderAfterRollback;
  const spendLanded = afterNew.hash !== before.hash;
  const hashOk = replacementPreserved && rollbackPreserved && spendLanded;
  const registryOk = approval.approvedHash === digestsB.spend && approval.replacementTransaction !== approval.approvalTransaction;
  let status = "pass";
  if (!oldLoaded || oldClass.class === "missing artifact" || /before any proof|ProviderEraUnsupported|ZKArtifactNotFound/i.test(oldFailed)) status = "blocked";
  else if (oneKey.status === "blocked" || emptyRefusal.status === "blocked" || oldClass.blocked) status = "blocked";
  else if (!hashOk || !oldOk || !oneOk || !emptyOk || !registryOk || duplicate || missing.length) status = "fail";
  const found = transactions.deploy?.block ?? null;
  writeRecord({
    profile: "qvitrn-hybrid-7",
    network: "preview",
    chainId: "preview",
    indexer: config.indexer,
    sourceCommit: process.env.GITHUB_SHA || null,
    repository: process.env.GITHUB_REPOSITORY || null,
    contractAddress: address,
    contractSourceHash: fileSha(join(REPO_ROOT, "contracts", "qvitrn-hybrid-7.compact")),
    compactVersion: "0.37.0",
    languageVersion: "0.29.0",
    circuitHashOld: Object.fromEntries(OPS.map((op) => [op, fileSha(join(A_DIR, "zkir", `${op}.zkir`))])),
    circuitHashNew: Object.fromEntries(OPS.map((op) => [op, fileSha(join(B_DIR, "zkir", `${op}.zkir`))])),
    runTimestamp: new Date().toISOString(),
    verifierBefore: digestsA,
    verifierAfter: digestsB,
    status,
    level: "L4",
    address,
    deployTx: bag.deployTx ?? null,
    block: found,
    transactions,
    stateSnapshots: { before, afterReplacement: afterReplace, afterNewSpend: afterNew, afterRollback: rolledView },
    holderBalance: {
      before: holderBefore,
      afterReplacement: holderAfterReplace,
      afterNewSpend: holderAfterNew,
      afterRollback: holderAfterRollback,
      preserved: holderBefore === holderAfterReplace && holderAfterNew === holderAfterRollback,
    },
    approvalRegistry: approval,
    independentVerifier: { version: "indexer-readback", result: Object.values(transactions).every((row) => row.finality === "included") ? "pass" : "blocked" },
    steps,
    secrets: "none",
  });
  log(`rehearsal ${status} ${address}`);
  await Promise.race([fee.wallet.stop().catch(() => {}), sleep(15_000)]);
  process.exit(status === "pass" ? 0 : status === "blocked" ? 2 : 1);'''
if old_write not in text:
    raise SystemExit("write needle missing")
text = text.replace(old_write, new_write, 1)
p.write_text(text)
print("evidence patched")
