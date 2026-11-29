# Georgia · Revenue Service electronic waybills

The Revenue Service exposes electronic goods transport documents through its WayBill SOAP service. An authorized taxpayer can provision a service user. GovAPI reads the status of a specific waybill. [Official service](https://services.rs.ge/WayBillService/WayBillService.asmx) · [Waybill protocol](https://eservices.rs.ge/Docs/el-zednadebis_protokoli.pdf)

## Read a waybill

1. Arrange a service username, password and the numeric ID of an existing synthetic waybill the operator is authorized to access. The published guide describes test users on the same service URL. Confirm the current testing arrangement and record ownership with the operator before using that host. [Service and test-user documentation, pages 3–4](https://eservices.rs.ge/Docs/el-zednadebis_protokoli.pdf)
2. Set `GOVAPI_GE_STATUS_USERNAME` and `GOVAPI_GE_STATUS_PASSWORD` in the Core process environment. In the status configuration outside the checkout, map a neutral alias to that ID under `ge`, for example `{"ge":{"pilot-waybill":"<existing waybill ID>"}}`.
3. Launch Core with `python serve.py --plugin plugins/ge.json --status-config <private-file>`. Select **Georgia**, the local alias and **Check status**. A bot can pass `ge` and the alias to `get_provider_status`.
4. Core calls `get_waybill` using SOAP over HTTPS POST. This operation reads one document. It matches the direct `WAYBILL/ID` to the request and reads the direct `WAYBILL/STATUS`. The protocol labels codes 0, 1 and 2 as saved, activated and closed. Its lookup example also returns -2 without explaining its meaning, so Core shows **Provider code -2**. Nested goods and child waybills have separate IDs. Buyer details, addresses, goods and amounts from the response are discarded. [Operation](https://services.rs.ge/WayBillService/WayBillService.asmx?op=get_waybill) · [Fields and example, pages 10–13](https://eservices.rs.ge/Docs/el-zednadebis_protokoli.pdf)

## Existing public clients

An independent MIT-licensed Python client implements Revenue Service waybill operations. A separate public project already offers an MCP server and CLI for Revenue Service tools. The Python project's license applies to that client. [rsge-python](https://github.com/Kuduxaaa/rsge-python) · [rs-mcp](https://github.com/Parsa-29/rs-mcp)

Verification used synthetic SOAP fixtures. Provider verification needs the service user and an existing authorized test waybill.
