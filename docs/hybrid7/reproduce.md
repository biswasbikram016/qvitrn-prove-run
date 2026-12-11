# Reproduce the hybrid-7 rehearsal

Preview only. Use your own fee wallet. Do not put a seed in the repository, a log, or an issue.

## What a pass is

The same nine steps as [the rehearsal note](https://github.com/BikramBiswas786/qvitrn-mode1/blob/agent/61-hybrid7/docs/hybrid7/rehearsal.md). The record status is `pass` only when each chain step has a public transaction reference, one committee key is refused, two keys replace every verifier key, the application state hash does not change, the old artifacts fail, the new artifacts spend, rollback restores the old artifacts, the committee counter increments, and an empty committee refuses a later replacement.

The Actions conclusion must also be `success`. A cancelled job is not a pass, even if a log line said pass before the cancel.

Do not use the word automatic. One completed pass is not an outside review.

## Run it

1. Clone `BikramBiswas786/qvitrn-mode1` at `agent/61-hybrid7` (`3955305953412e5b8fcef1287aa913245d9aee8f`).
2. Put a Preview fee-wallet file at `~/.qvitrn/wallet.json` with `network` set to `preview` and a 64-hex or 128-hex `seed`. That file stays outside the clone.
3. Install Compact 0.37.0 and run `sh scripts/hybrid7/compile-keys.sh` for `contracts/qvitrn-hybrid-7.compact` and `contracts/qvitrn-hybrid-7b.compact`.
4. Start proof server `midnightntwrk/proof-server:9.0.2` on `127.0.0.1:6300`.
5. Apply the committed runner patch in this repository, `patch-rehearsal.py`, from the mode1 directory. It retries indexer 503s and decodes ledger-v9 contract state. It does not change the pass rule.
6. Run `node scripts/hybrid7/run-rehearsal.mjs`.
7. Read `evidence/rehearsal.json`. Status `pass`, `blocked`, or `fail` is the result. A tooling failure is `blocked`. A failed check is `fail`.

## Completed passes

- [Run 48614647270](https://github.com/biswasbikram016/qvitrn-prove-run/actions/runs/48614647270) (run 15), conclusion `success`. Contract `96da92585feb8370201cb3b7a7c62e5d325aaeda01f9376d0eff953cf6c8059a`, deploy `00622761937470d35f94078327d0fab008626092020e73b14f66fd69597cbee925`, block 484487.
- [Run 48718620320](https://github.com/biswasbikram016/qvitrn-prove-run/actions/runs/48718620320) (run 17), conclusion `success`. Fresh contract `a0abc88db08d6c088f761ff9f0677dba80a799464ebcd9e825fdffc8108cf1ce`, deploy `00a50dd9290086b2b5e0974740922c777015821a478f3367fa259bd6e17973ed5d`, block 490980. Artifact zip SHA-256 `d1cdd51f868637f88116416d02c6dc34316d4d85dcab68c6e6eeb2ae94bb448b`. Record SHA-256 `ded23e83f181924f7d5e15f6703574b4ab632c04afaabf9a132549af1e1e4199`.

[Run 48655237855](https://github.com/biswasbikram016/qvitrn-prove-run/actions/runs/48655237855) is run 16. Its conclusion is `cancelled`, not `success`. It is not a second pass. The file `evidence/rehearsal-run16.json` was uploaded from that cancelled job. Do not use it as a completed reproduction.

## Known labels from run 15

Step 3 node code 136. Step 8 node code 134. Step 5 old artifacts failed in the client (`ZKArtifactNotFoundError`), not at the node.

Run 17 used the same pipeline and the same pass criteria on a fresh contract.
