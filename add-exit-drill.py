from pathlib import Path

p = Path("scripts/hybrid7/run-rehearsal.mjs")
text = p.read_text()
needle = "  if (!bag.baselineDone) {"
insert = r'''  async function exitFungible() {
    const index = minterCursor;
    const nextKey = keyOf(minterAccount, secretAt(bag.minterSecrets, index + 1));
    const destination = pad("dest-exit");
    const commitment = pad("commit-exit");
    const asset = pad("fungible");
    const previous = lastCursor;
    const intent = original.pureCircuits.intentOf(
      chain, here, minterAccount, asset, empty, previous, commitment, destination, pad("exit"),
      original.pureCircuits.wordOf(0n), previous, nextKey, scheme,
    );
    const tx = await prove(original, A_DIR, "minter", index, "exit", [
      chain, here, minterAccount, destination, commitment, asset, empty, nextKey, scheme,
      sign(intent, minterEd), minterPk,
    ], address);
    minterCursor += 1;
    ops.push({ op: "exit", tx });
    log(`exit ${tx}`);
    const view = await refreshCursor(address);
    return { tx, balance: view?.accounts?.[0]?.balance ?? null };
  }

  if (process.env.QVITRN_DRILL === "exit") {
    if (!bag.baselineDone) {
      await register("minter", minterAccount, minterPk, minterEd);
      await spend(original, A_DIR, "issue", 100n, empty, empty, empty);
    }
    const burned = await exitFungible();
    const receipt = original.pureCircuits.exitReceiptId(
      minterAccount, pad("dest-exit"), pad("commit-exit"), pad("fungible"), empty,
    );
    const record = {
      profile: "qvitrn-hybrid-7",
      drill: "exit",
      status: burned.balance === "0" ? "pass" : "fail",
      level: "L4",
      address,
      deployTx: bag.deployTx ?? null,
      exitTx: burned.tx,
      balanceBefore: "100",
      balanceAfter: burned.balance,
      receiptId: hexOf(receipt),
      note: "The receipt is stored on this contract. No other contract can read it until Midnight confirms that feature.",
      secrets: "none",
    };
    writeFileSync(join(REPO_ROOT, "evidence", "exit.json"), `${JSON.stringify(record, null, 2)}\n`);
    log(`exit drill ${record.status} ${address}`);
    await Promise.race([fee.wallet.stop().catch(() => {}), sleep(15_000)]);
    if (record.status !== "pass") throw new Error("exit did not burn the fungible balance");
    process.exit(record.status === "pass" ? 0 : 1);
  }

  if (!bag.baselineDone) {
'''
if "QVITRN_DRILL" in text:
    print("exit drill already present")
else:
    if needle not in text:
        raise SystemExit("baseline needle missing")
    p.write_text(text.replace(needle, insert, 1))
    print("exit drill inserted")
