# StudioNet deployment

PackRelay's constructor finalized successfully on StudioNet, chain ID 61999. The deployed source matched the local contract digest and the initial order count was zero.

| Field | Value |
| --- | --- |
| Contract address | [0x69ED50cCaF7921E8c11466ece872B462efb25A39](https://explorer-studio.genlayer.com/address/0x69ED50cCaF7921E8c11466ece872B462efb25A39) |
| Deployment receipt | [Transaction](https://explorer-studio.genlayer.com/tx/0x2fbc6d48aa0e5a690f75ff1097248545e822d1c2007f9057be6cdfe41d78c901) |
| Source SHA-256 | `fcb9e9c45df1dd10b169c82145c2f4c8f62f7883f1f11c4af710864ea56ec5f0` |

The deployment uses a dedicated test wallet funded through the StudioNet faucet. Each buyer and supplier manages their own records with their own wallet.

An initial transaction reverted because it omitted the StudioNet fee distribution. The finalized deployment used GenLayer JS 2.2.0 with a quote from the active StudioNet fee policy. [Initial receipt summary](verification/initial-deployment-attempt.json)

The JSON deployment record includes the public deployer, transaction hash and status. Run `npm run verify:live` to repeat the receipt, code and count checks.
