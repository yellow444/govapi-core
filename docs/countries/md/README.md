# Moldova · MNotify TEST notification

MNotify requires a registered client certificate, an allowlisted egress IP (or VPN/route) and an operator-owned TEST profile. The documented testing base is `https://mnotify.staging.egov.md:8443`; production is a separate host and is not used here. [Integration development](https://egov-moldova.github.io/egov4dev/en/guides/mnotify/integration-development/) · [API reference](https://egov-moldova.github.io/egov4dev/en/guides/mnotify/api-reference/) · [Examples](https://egov-moldova.github.io/egov4dev/en/guides/mnotify/examples/)

## Core operation

For ordinary read-only status, configure only the external operation directory and registered mTLS certificate/key outside Git:

```powershell
$env:GOVAPI_MD_TEST_DIR = 'C:\Operator\GovApi\mnotify-test'
$env:GOVAPI_MD_TEST_CERT = 'C:\Operator\Secrets\mnotify-test.crt'
$env:GOVAPI_MD_TEST_KEY = 'C:\Operator\Secrets\mnotify-test.key'
```

The mailbox is fixed by local configuration; the UI accepts no recipient, subject or body. Start Core with a status mapping outside the checkout:

```powershell
python .\serve.py --plugin .\plugins\md.json --status-config 'C:\Operator\GovApi\status.json'
```

To deliberately expose the one-shot human send button, additionally set the fixed mailbox and pass the explicit flag:

```powershell
$env:GOVAPI_MD_TEST_MAILBOX = 'operator-test@example.invalid'
python .\serve.py --plugin .\plugins\md.json --status-config 'C:\Operator\GovApi\status.json' --mnotify-test-send
```

Use `{"md":{"operator-notification":"operator-test"}}` in that external mapping. The UI's **Send one Email to TEST** button requires deliberate confirmation and sends exactly one synthetic low-priority Email with fixed Romanian/English subject, body and short body. The operation file is created atomically. A second click reads the existing operation; it never sends again. A timeout is retained as **Outcome unknown** and is never retried automatically.

## Read-only status and privacy boundary

Core calls only `GET /api/Notification/{id}` on the fixed staging host using the registered mTLS client and exact UUID saved for that operation. It returns the canonical MNotify status as-is: `Sent`, `Delivered` and `Read` remain distinct, and recipients, message body and secrets are excluded. `get_provider_status(country="md", alias="operator-notification")` uses the same read path. Bell may archive the first locally observed status for the same organization through the existing feed/archive mechanism; its `observed_at` is local observation time, not a provider event timestamp.

To collect an observation, leave Core running and execute the following from the Bell checkout. Keep the database and export outside both repositories.

```powershell
python bell.py --notify md --reference operator-notification --organization pilot-office --environment test --db "<archive.sqlite>" --output "<feed.json>"
```

Restart Core with the same mapping plus `--bell-feed "<feed.json>"`. Ask a connected bot for `list_notifications(country="md", reference="operator-notification")` or open the Moldova notifications pane. Repeated observations preserve the first observed time for each distinct status. Keep the same alias for the same operation.

The HTTP, Bell and MCP paths were exercised against a local synthetic transport. A provider run requires the registered STISC certificate, allowed TEST network, and an address controlled by the operator. The `.invalid` address above is an example to replace locally.

## Free/public alternatives

The eGov4Dev repository publishes runnable MNotify examples and documentation. This is client/reference material, not proof that the hosted MNotify service or another sender's mailbox is open to the public. [Examples source](https://github.com/egov-moldova/egov4dev)
