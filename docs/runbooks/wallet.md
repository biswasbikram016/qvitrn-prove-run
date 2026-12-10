# Fee wallet on the runner

The rehearsal workflow copies `local-secrets/wallet.json` to the runner home and sets mode 600. The log prints `fee wallet staged`. It does not print the seed.

The dust snapshot is copied to `/tmp` the same way.

`local-secrets/` is a private checkout of this repository. Do not copy that directory into `BikramBiswas786/qvitrn-mode1` or any public repository.

A scan of job 149396062696 showed the fee address truncated as `mn_addr_preview1…` and no seed assignment. If a later log prints a 64-hex or 128-hex seed or a 24-word phrase, rotate that wallet before the next run.

The canonical account could not receive a push from this login (403). Secrets stay on this private runner.
