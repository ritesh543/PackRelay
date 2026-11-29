# Setup

The released deployment is listed in [DEPLOYMENT.md](../DEPLOYMENT.md). In [GenLayer Studio](https://studio.genlayer.com), import the address to inspect the deployed record or upload `contracts/pack_relay.py` to create a new instance. The constructor takes no arguments.

To deploy your own instance from the repository, run `npm ci`. Create a local `.env` from `.env.example` and set `STUDIONET_PRIVATE_KEY` to a StudioNet test wallet key. Credit that test account through the Studio faucet before submitting.

```sh
node --env-file=.env deploy/studionet.mjs submit
node deploy/studionet.mjs wait
node deploy/studionet.mjs verify --state deployments.local.json
node deploy/simulate.mjs --state deployments.local.json
```

The deployment script checks chain ID 61999 and quotes the active StudioNet fee policy before signing. The constructor uses the SDK fee estimate with one round and an execution budget of four times the current GenVM startup floor. It stores the transaction hash in a local journal so rerunning submit can resume from the same transaction. If the original broadcast response was uncertain, check that test wallet's explorer transaction history before attempting a fresh deployment.

For the packaged deployment, `npm run verify:live` checks the receipt, source digest and public order count. `npm run simulate:live` runs sample calls through the StudioNet RPC using unsigned simulation.
