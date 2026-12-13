# GovAPI Python SDK

Read capabilities, public application status and local Bell observations from GovAPI Core's loopback v1 HTTP API.

```python
from govapi_client import Client, Reference

ref = Reference("au", "nsw-development-application", "public-example")
with Client() as client:
    print(client.get_status(ref).value.label)
```

Run a compatible GovAPI Core process locally before making a call. See the [SDK guide](https://github.com/yellow444/govapi-core/tree/main/sdk) for setup, supported sources and error handling.
