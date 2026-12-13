# GovAPI SDKs

The Go and Python SDKs share the same read-only API. They connect to a running GovAPI Core instance on the same host by default. Applications can use them for public status and Bell observations. They keep provider credentials and data access in Core and Bell.

This release supports NSW development applications and Canterbury resource consents. A status query can use the rotating public example or a fixed alias. To collect observations, configure a fixed alias and connect its Bell export using the [Bell guide](../docs/PUBLIC_STATUS_OBSERVATIONS.md).

## Run Core locally

From a Core checkout containing the SDK API, run:

    python serve.py --plugin plugins/au.json --plugin plugins/nz.json

Core listens on 127.0.0.1:8765 and checks the Host header. Keep the interface on loopback. The SDKs make no requests at construction and perform no automatic retries by default.

## Go

    go get github.com/yellow444/govapi-core/sdk/go@v0.1.0

```go
import (
    "context"

    govapi "github.com/yellow444/govapi-core/sdk/go"
)

client, err := govapi.NewClient("", govapi.Options{})
if err != nil {
    return err
}
ref := govapi.Reference{Country: "au", ServiceID: "nsw-development-application", Alias: "public-example"}
result, err := client.GetStatus(context.Background(), ref)
```

All methods accept a context. Tune the default ten-second deadline or supply an HTTP client via Options. Use errors.As for APIError, ProtocolError, TransportError and IncompatibleVersionError. An earlier caller deadline takes precedence.

## Python

    python -m pip install govapi-client==0.1.0

```python
from govapi_client import Client, Reference

ref = Reference("au", "nsw-development-application", "public-example")
with Client() as client:
    result = client.get_status(ref)
    print(result.value.label)
```

Python ships annotated immutable models. Set a default or per-call timeout, or inject an httpx transport for testing. The synchronous transport applies timeouts to network operations and the client also checks elapsed time while reading. Catch GovAPIError for server problems or the dedicated transport, timeout, protocol and version exceptions.

## HTTP contract

| Method and path | Result |
| --- | --- |
| GET /api/v1/capabilities?country=au | Services exposed by the configured plugins. The country filter is optional. No provider request is made. |
| GET /api/v1/status/{country}/{service_id}/{alias} | Source status and the UTC time Core read it. |
| GET /api/v1/observations/{country}/{service_id}/{alias}?limit=25 | Bell observations in exported order, with an optional cursor for the next page. |

Observations are read independently of the provider. Existing Bell exports order items by their first-observed timestamp. Each paginated walk uses a bounded snapshot of the verified export, with a five-minute lifetime and a process-local cursor. If a cursor expires, call without a cursor to start a new walk. Restarting Core invalidates prior cursors. None of these routes starts a Bell watch or submits anything to a provider.

Success uses application/json, with api_version set to 1. Errors use application/problem+json, with HTTP status, a stable code and retryable. See [RFC #165](https://github.com/yellow444/govapi-core/issues/165) for the shapes and typed error handling.
