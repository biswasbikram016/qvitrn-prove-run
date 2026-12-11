# Follow-up after hybrid-7 run 15

December 11, 2026. Preview only. No mainnet. No seed is in this file.

## Passed

Run 48614647270 on this repository finished `rehearsal pass` for contract `96da92585feb8370201cb3b7a7c62e5d325aaeda01f9376d0eff953cf6c8059a`, deploy `00622761937470d35f94078327d0fab008626092020e73b14f66fd69597cbee925`, block 484487. The artifact zip SHA-256 is `27f50871a8cf700d771b08b0a11e89aec7473d31be6a8bf91d9cf008173a930f`. The original record SHA-256 is `15151664b0edcd799a3b368c06f332ed2927874c47e3be7f0fedcc323def8d6b`.

The hardened copy adds the node refusals, the client-side label, the balances from the job log, and provenance. It does not invent readbacks the log did not print.

- Step 3 is a node refusal: `1010: Invalid Transaction: Custom error: 136`. No transaction was included.
- Step 8 is a node refusal: `1010: Invalid Transaction: Custom error: 134`. The empty contract was `ac1a5846bdfa5034d8e72d238aa27ba05325b5b171041bd70485e4ddae99ec36`.
- Step 5's old-artifact failure is client-side (`proveTx` / `ZKArtifactNotFoundError`), not a node response.
- Fungible balances in the log: 100, 90, 90, 90, 90, 89, 88.

## Reproduction

Run 48655237855 used the same workflow commit `6bb1d1bee6bdeeb575f7c47ffe968dbee10c9cc4` and the same pass rule. The script printed `rehearsal pass` for a fresh contract `904a6e3192cc9fb45ca45356f0770e3f0c094ccb02dde06b7854a21f7d74abe4`, deploy `00e21646ee18af061acc55e5f115f3dbe41cfcc8972a57713a50377f07595ddbc2`, block 486605. The record is `evidence/rehearsal-run16.json`. Artifact zip SHA-256 `0144b49015efc3fa4735b424156c5b3fed83dd81c64b86cd99e5ab1e9c95888d`. GitHub marks the run cancelled because `wallet.stop()` did not return and the node process was still open when the job was cancelled at 00:10Z. The pass file had already been written. That is not a failed check.

## Exit

Run [48679466553](https://github.com/biswasbikram016/qvitrn-prove-run/actions/runs/48679466553) deployed a throwaway contract, issued 100, and called `exit`. Status `pass`. Balance after is `0`. Contract `523870ac8e287f17ca1f772337436df163bab7605d362ab3caf2a80dfcde1263`. Exit transaction `00304bc87eb1b995f175476135a96294d80c030ab321fb02d47d6b291647e8a871`. The receipt stays on this contract. No other contract can read it until Midnight confirms that feature. The first attempt, run 48655901527, was node custom error 196 because it spent the same DUST coin as the reproduction.

## Custody

The in-memory 2-of-3 check in `scripts/committee/shamir.mjs` returned restore-two pass, one-share refuse pass, tampered-share refuse pass. It printed no key. An on-chain maintenance update signed by two separately held key-manager shares still needs the holders named in section 8 of the project record.

## Canonical repository

Pushing to `BikramBiswas786/qvitrn-mode1` returned 403 for this account. The fork is `biswasbikram016/qvitrn-mode1`, branch `agent/71-evidence`. The owner merges that into the canonical repository. CI stays on this private runner because the old account ran out of free proving minutes.

## Not done

An independent audit, Preprod, an institutional pilot, mainnet, a real post-quantum proof system, and any replacement of the five lost-key committees.

## Wording

On Midnight Preview the maintenance authority replaced the verifier keys on a live governed contract. The address stayed the same. State written before the replacement was still there after rollback. This is the mechanism Midnight describes for upgrades. A real proof-system change and a post-quantum verifier are still ahead.
