# PackRelay

PackRelay is one GenLayer Intelligent Contract for packaging substitutions and split fulfillment. When an ordered carton is unavailable, a buyer can compare another supplier's lot against the original dimensions, pack size and written requirements. Qualified lots can be reserved across multiple suppliers while each lot's available stock also accounts for reservations placed by other buyers.

The contract checks numeric requirements directly. For each written requirement, the leader and validators review the same supplier evidence and compare the decision and its cited line. A buyer can reserve packs only after all requirements pass. A shipment requires a supplier dispatch and a buyer receipt. Rejected packs reopen demand while the shipment stays deducted from the supplier's batch.

[StudioNet deployment](DEPLOYMENT.md) records the contract address and deployment transaction. [Contract API](docs/CONTRACT.md) defines the inputs, roles and quantity invariants. [Worked example](docs/EXAMPLE.md) shows an order split across two suppliers.

## Try the contract

Import its address into [GenLayer Studio](https://studio.genlayer.com) and read `counts()`. A buyer starts with `open_order`. A supplier uses a separate account for `list_lot`. Both specifications are JSON strings in the shapes shown in [scenario.json](examples/scenario.json).

Verify the deployed source and simulate one opening call and three sample lot reviews with Node.js 22 or newer.

```sh
npm ci
npm run verify:live
npm run simulate:live
```

Run the state workflow tests with Python 3.12 and the pinned GenVM SDK.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

[Setup](docs/SETUP.md) covers importing the public contract and deploying another instance. The first Direct Mode run downloads GenVM v0.2.16. The [verification report](verification/README.md) records the checks for this release. From the extracted project root, run `sha256sum -c MANIFEST.sha256` to verify the distributed files.
