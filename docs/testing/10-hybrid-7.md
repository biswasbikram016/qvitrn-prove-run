# hybrid-7

Level L4 for the governed rehearsal on Midnight Preview. Not an audit. Not mainnet.

Contract `96da92585feb8370201cb3b7a7c62e5d325aaeda01f9376d0eff953cf6c8059a`. Deploy transaction `00622761937470d35f94078327d0fab008626092020e73b14f66fd69597cbee925`, block 484487. Record: [run 48614647270](https://github.com/biswasbikram016/qvitrn-prove-run/actions/runs/48614647270).

On Midnight Preview we replaced all verifier keys on a live governed contract through its maintenance authority. The address, state and balances stayed the same, and it rolled back cleanly. This is the mechanism Midnight describes for upgrades. A real proof-system change and a post-quantum verifier are still ahead.

The circuit still checks a Keccak-256 preimage and an Ed25519 signature. It does not check ML-DSA. A spend is not post-quantum end to end.

Step 3 was refused by the node, custom error 136. Step 8, the empty committee, was refused by the node, custom error 134. The old artifacts after the replacement failed in the client, not at the node.

hybrid-6 is unchanged.
