---
name: govapi-nsw-planning-readonly
description: Check the published stage and any reported decision outcome for a public NSW development application using local GovAPI Core and its read-only MCP bridge. Use for the built-in City of Sydney demo or for a specific public application already mapped to a local alias.
license: Apache-2.0
---

# NSW planning application status

Use the local GovAPI MCP connection for a single public status lookup requested by the user. The built-in example needs no NSW account, credentials, or Bell connection. If GovAPI is missing or the Australia adapter is unavailable, give the operator the relevant step in [Local setup](references/local-setup.md).

1. Read `govapi://local/capabilities`. Confirm that `au` advertises `get_provider_status`. For the demo, confirm that it also advertises `public-example`.
2. For the demo, call `get_provider_status` with `{"country":"au","alias":"public-example"}`. It selects a recent City of Sydney application and can change between calls. For a specific application, use the user’s existing Core-local alias. If the user only has a Planning Portal number, point them to the local mapping instructions and wait for the alias. Pass only the alias to MCP. Never substitute the demo for a requested application.
3. Use the returned `status` as the published status. For a value such as `Determined (Approved)`, report **Determined** as the stage and **Approved** as the published outcome. For bare `Determined`, say that the response did not include an outcome. Preserve other stages as returned, including **On Exhibition** and **Under Assessment**.
4. Include the check time in UTC and link to the [official NSW application tracking layer](https://mapprod3.environment.nsw.gov.au/arcgis/rest/services/Planning/Planning_Portal_Application_Tracking/MapServer/0). Label the time as the time of this check. The tool does not return the Planning Portal number or a record-specific link. Identify the record as the rotating demo or by its local alias.

If the lookup fails, report that the status could not be verified and give the reason if available. A timeout, missing record, or ambiguous match gives no evidence about the decision. Stay within catalog/capability reads and a single NSW status read. Do not file or change applications, set up monitoring or notifications, call Bell tools, or request applicant details.
