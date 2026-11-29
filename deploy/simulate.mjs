import assert from "node:assert/strict";
import { resolve } from "node:path";
import { parseArgs } from "node:util";
import { connect, pace, readJson, root, saveJson, shortError } from "./studionet.mjs";

const { values } = parseArgs({ options: { state: { type: "string" }, output: { type: "string" } } });
const fixture = readJson(resolve(root, "examples/scenario.json"));
const out = values.output && resolve(values.output);

async function main() {
  const deployment = readJson(values.state ? resolve(values.state) : resolve(root, "deployment_info.json"));
  const entry = deployment.deployments.PackRelay;
  assert.equal(entry.status, "FINALIZED");
  assert.equal(entry.execution_result, "SUCCESS");
  assert.equal(deployment.chain_id, 61999);
  const { address } = entry;
  const { client } = await connect();
  const report = { network: "studionet", address, mode: "rpc_simulation", cases: {} };
  const order = JSON.stringify(fixture.order);
  const checks = [
    {
      name: "open_order",
      method: "open_order",
      args: [fixture.order_ref, fixture.requested_packs, order],
      verify: (result, counts) => assert.equal(Number(result), counts.orders),
    },
    {
      name: "qualified_lot",
      method: "preview",
      args: [order, JSON.stringify(fixture.qualified_lot)],
      verify: result => assert.deepEqual(JSON.parse(result), {
        qualified: true, numeric_failures: [],
        checks: [{ decision: "MET", line: 0 }, { decision: "MET", line: 1 }],
      }),
    },
    {
      name: "contradictory_lot",
      method: "preview",
      args: [order, JSON.stringify(fixture.conflicting_lot)],
      verify: result => assert.deepEqual(JSON.parse(result), {
        qualified: false, numeric_failures: [],
        checks: [{ decision: "CONFLICT", line: 0 }, { decision: "MET", line: 1 }],
      }),
    },
    {
      name: "oversize_lot",
      method: "preview",
      args: [order, JSON.stringify(fixture.oversize_lot)],
      verify: result => assert.deepEqual(JSON.parse(result), {
        qualified: false, numeric_failures: ["length"], checks: [],
      }),
    },
  ];
  for (const check of checks) {
    const result = { method: check.method };
    report.cases[check.name] = result;
    try {
      await pace();
      result.before = JSON.parse(await client.readContract({ address, functionName: "counts" }));
      await pace();
      const raw = await client.simulateWriteContract({ address, functionName: check.method, args: check.args });
      result.returned = typeof raw === "bigint" ? Number(raw) : raw;
      await pace();
      result.after = JSON.parse(await client.readContract({ address, functionName: "counts" }));
      assert.deepEqual(result.after, result.before, "simulation changed persistent counts");
      check.verify(raw, result.before);
      result.status = "PASS";
    } catch (error) {
      result.status = "UNVERIFIED";
      result.error = shortError(error);
      result.rpc_details = error.details;
    }
    console.log(check.name, result.status, result.rpc_details ?? result.error ?? "");
    if (out) saveJson(out, report);
  }
  report.checked_at = new Date().toISOString();
  report.passed = Object.values(report.cases).filter(result => result.status === "PASS").length;
  report.total = checks.length;
  if (out) saveJson(out, report);
  if (report.passed !== report.total) process.exitCode = 1;
}

main().catch(error => {
  console.error(shortError(error));
  process.exitCode = 1;
});
