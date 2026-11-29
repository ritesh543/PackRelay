# Verification evidence

| Check | Result | Evidence |
| --- | --- | --- |
| GenLayer Direct Mode | 24 tests passed, including exact leader and validator result checks. | [Test output](direct-tests.txt), [JUnit report](direct-tests.xml) |
| StudioNet deployment | One successful finalized constructor. The deployed source matches the packaged script. | [Deployment record](../deployment_info.json), [Independent live read](studionet-verification.txt) |
| Published API | 18 public methods and a zero-argument constructor. | [Live schema](../contract_schema.json) |
| StudioNet RPC simulation | The order-opening call and three qualification cases returned the expected results. Persistent record counts remained the same. | [Simulated results](studionet-simulations.json) |

The Direct Mode suite runs the contract with the pinned GenVM SDK. It uses mocked model output to exercise mismatched citations, invalid results, incompatible offers, exhausted stock, split deliveries, and replays. The StudioNet preview cases cover a match, explicit conflicting evidence and a numerical rejection. The finalized transaction creates the contract instance. The four scenarios run through RPC simulation.
