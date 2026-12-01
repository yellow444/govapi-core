# Typed evidence for service operations

`../countries/OPERATION_EVIDENCE.json` is a versioned, additive evidence sidecar for the service directory. Each configured record maps the exact `(ISO 3166-1 alpha-3 jurisdiction, current OPERATIONS.md service name)` pair to a stable `service_id`. A service rename must update that mapping deliberately; duplicate IDs, duplicate mappings and mappings without a current service row are rejected.

Each mapped service explicitly lists `submission`, `status`, `provider_event`, `addressed_notice`, `receipt` and `local_observation`. Every entry repeats its `operation` key so the loader can reject a record moved to another operation array. It also has a `kind`, `environment`, repository-relative or public `ref`, `observed_at` and nullable `independent_ref`. A null observation time means the reviewed source does not establish when the evidence itself was observed. Null `independent_ref` means no separate corroborating evidence is claimed. Empty operation arrays mean no evidence is configured here; they do not prove an operation is unavailable. Use the existing `deferred_check` role and instructions for the next operator step.

Kinds describe the evidence boundary:

- `source_only`: official documentation or a published contract, without an observed operation.
- `local_fixture`: synthetic/local fixture behavior, not provider traffic.
- `offline`: a saved artifact processed without a live call.
- `operator_saved`: an operator-held original or receipt was checked locally.
- `public_read`: an unauthenticated official public source was read.
- `provider_test`: a synthetic operation was observed in the named provider TEST environment.
- `human_deferred`: the check requires an authorized human/operator and has not been completed.

A local observation is its own operation. It cannot establish an addressed notice or provider receipt. Fixture/offline evidence is rejected for those operation types. Evidence classification is intentionally configured for six services: Germany FIT-Connect and Poland KSeF have documented provider TEST evidence; Lebanon PPA and Kiribati CPU procurement retain public-read/local-fixture boundaries; Nicaragua VUCEN/CNRCST and Togo SNCJ contain official source-only operation descriptions after their guides merged. Nicaragua and Togo have no provider TEST, receipt, provider-event or local-observation records. All other services retain their existing catalog payload without typed evidence fields.
