# Reproduce the hybrid-7 rehearsal

Preview only. Use your own fee wallet. Do not put a seed in the repository, a log, or an issue.

## What a pass is

The same nine steps as [the rehearsal note](https://github.com/BikramBiswas786/qvitrn-mode1/blob/agent/61-hybrid7/docs/hybrid7/rehearsal.md). The record status is `pass` only when each chain step has a public transaction reference, one committee key is refused, two keys replace every verifier key, the application state hash does not change, the old artifacts fail, the new artifacts spend, rollback restores the old artifacts, the committee counter increments, and an empty committee refuses a later replacement.

Do not use the word automatic. One pass is not an outside review.

## Run it

1. Clone `BikramBiswas786/qvitrn-mode1` at `agent/61-hybrid7` (`3955305953412e5b8fcef1287aa913245d9aee8f`).
2. Put a Preview fee-wallet file at `~/.qvitrn/wallet.json` with `network` set to `preview` and a 64-hex or 128-hex `seed`. That file stays outside the clone.
3. Install Compact 0.37.0 and run `sh scripts/hybrid7/compile-keys.sh` for `contracts/qvitrn-hybrid-7.compact` and `contracts/qvitrn-hybrid-7b.compact`.
4. Start proof server `midnightntwrk/proof-server:9.0.2` on `127.0.0.1:6300`.
5. Apply the committed runner patch in this repository, `patch-rehearsal.py`, from the mode1 directory. It retries indexer 503s and decodes ledger-v9 contract state. It does not change the pass rule.
6. Run `node scripts/hybrid7/run-rehearsal.mjs`.
7. Read `evidence/rehearsal.json`. Status `pass`, `blocked`, or `fail` is the result. A tooling failure is `blocked`. A failed check is `fail`.

The private CI run of that same pipeline is [run 48614647270](https://github.com/biswasbikram016/qvitrn-prove-run/actions/runs/48614647270). A second run of the same workflow commit, [48655237855](https://github.com/biswasbikram016/qvitrn-prove-run/actions/runs/48655237855), printed pass for contract `904a6e3192cc9fb45ca45356f0770e3f0c094ccb02dde06b7854a21f7d74abe4`, deploy `00e21646ee18af061acc55e5f115f3dbe41cfcc8972a57713a50377f07595ddbc2`, block 486605. The saved record is `evidence/rehearsal-run16.json`. The GitHub conclusion is cancelled because the process did not exit after writing that file. An outside reviewer has not reproduced it.

## Known labels from run 15

Step 3 node code 136. Step 8 node code 134. Step 5 old artifacts failed in the client (`ZKArtifactNotFoundError`), not at the node.
