# Custody rehearsal

## Done locally

`scripts/committee/shamir.mjs` in the mode1 tree splits a 32-byte payload into three shares, threshold two, and restores from two shares. A local run of `shamirSelfTest()` returned:

- restore from two shares: pass
- one share: pass (refused)
- tampered share: pass (refused)

No share, secret, or restored bytes were printed.

## Not done on chain

A maintenance update signed by two distinct holders, with keys produced by the key-manager flow and stored apart, has not been sent. The owner has to name those holders. The throwaway committee inside the CI rehearsal is not that flow.
