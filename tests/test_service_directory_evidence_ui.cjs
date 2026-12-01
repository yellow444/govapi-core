const assert = require("node:assert/strict");
const test = require("node:test");
const serviceDirectoryEvidence = require("../web/service-directory.js");

test("unmapped service remains unclassified without inferring an operation state", () => {
  assert.equal(serviceDirectoryEvidence.rows({name: "Unmapped"}), null);
});

test("typed evidence labels provider TEST, public read, source-only, and local fixture distinctly", () => {
  const rows = serviceDirectoryEvidence.rows({
    operations: {
      submission: [{kind: "provider_test", environment: "Official TEST", observed_at: "2026-12-01"}],
      status: [{kind: "public_read", environment: "Official register"}],
      provider_event: [{kind: "source_only", environment: "Documented channel"}],
      addressed_notice: [],
      receipt: [{kind: "local_fixture", environment: "Synthetic local response"}],
      local_observation: [{kind: "human_deferred", environment: "Operator check pending"}],
    },
  });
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
});

test("unknown kinds and malformed operation arrays do not become positive claims", () => {
  const rows = serviceDirectoryEvidence.rows({operations: {
    submission: [{kind: "future_kind", environment: "Unrecognized"}],
    status: "provider_test",
  }});
  assert.equal(rows[0].evidence[0].kindLabel, "Unknown evidence kind");
  assert.equal(rows[1].state, "unknown");
});
