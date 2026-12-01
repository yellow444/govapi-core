const assert = require("node:assert/strict");
const test = require("node:test");
const serviceDirectoryEvidence = require("../web/service-directory.js");

test("unmapped service remains unclassified without inferring an operation state", () => {
  assert.equal(serviceDirectoryEvidence.model({name: "Unmapped"}), null);
});

test("typed evidence labels provider TEST, public read, source-only, and local fixture distinctly", () => {
  const model = serviceDirectoryEvidence.model({
    operations: {
      submission: [{kind: "provider_test", environment: "Official TEST", observed_at: "2026-12-01"}],
      status: [{kind: "public_read", environment: "Official register"}],
      provider_event: [{kind: "source_only", environment: "Documented channel"}],
      addressed_notice: [],
      receipt: [{kind: "local_fixture", environment: "Synthetic local response"}],
      local_observation: [{kind: "human_deferred", environment: "Operator check pending"}],
    },
  });
  const rows = model.operations;
  assert.deepEqual(rows.map(row => row.key), [
    "submission", "status", "provider_event", "addressed_notice", "receipt", "local_observation",
  ]);
  assert.equal(rows[0].evidence[0].kindLabel, "Provider TEST");
  assert.equal(rows[0].evidence[0].observedAt, "2026-12-01");
  assert.equal(rows[1].evidence[0].kindLabel, "Official public read");
  assert.equal(rows[2].evidence[0].kindLabel, "Source only");
  assert.equal(rows[3].state, "unknown");
  assert.equal(rows[4].evidence[0].kindLabel, "Local fixture");
  assert.equal(rows[5].evidence[0].kindLabel, "Human deferred");
  assert.equal(model.deferredCheckBound, false);
});

test("unknown kinds and malformed operation arrays do not become positive claims", () => {
  const model = serviceDirectoryEvidence.model({operations: {
    submission: [{kind: "future_kind", environment: "Unrecognized"}],
    status: "provider_test",
  }});
  const rows = model.operations;
  assert.equal(rows[0].evidence[0].kindLabel, "Unknown evidence kind");
  assert.equal(rows[1].state, "unknown");
  assert.equal(model.deferredCheckBound, false);
});

test("an explicit complete binding attaches only its selected operation and preserves empty evidence as unknown", () => {
  const check = {operations: ["addressed_notice"], role_and_access: "Applicant with a filed request",
    instructions: "Match a correction or ready notice to delivery."};
  const model = serviceDirectoryEvidence.model({deferred_check: check, operations: {
    submission: [], status: [], provider_event: [], addressed_notice: [], receipt: [], local_observation: [],
  }});
  assert.equal(model.deferredCheckBound, true);
  assert.equal(model.operations.find(row => row.key === "addressed_notice").state, "unknown");
  assert.deepEqual(model.operations.find(row => row.key === "addressed_notice").nextStep, {
    roleAndAccess: check.role_and_access, instructions: check.instructions,
  });
  assert.equal(model.operations.find(row => row.key === "status").nextStep, null);
});

test("missing, partial, duplicate, or unknown bindings retain generic-check fallback", () => {
  const operations = {submission: [], status: [], provider_event: [], addressed_notice: [], receipt: [], local_observation: []};
  for (const binding of [undefined, [], ["unknown"], ["status", "status"], ["status"]]) {
    const deferred_check = {operations: binding, role_and_access: "Unknown", instructions: ""};
    const model = serviceDirectoryEvidence.model({operations, deferred_check});
    assert.equal(model.deferredCheckBound, false);
    assert.ok(model.operations.every(row => row.nextStep === null));
  }
});
