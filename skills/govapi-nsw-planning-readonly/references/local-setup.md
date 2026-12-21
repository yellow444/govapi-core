# Local setup

This free skill uses a GovAPI Core checkout and the GovAPI MCP bridge on the same machine. The MCP client starts the bridge over stdio. Core listens on loopback and needs internet access to read the public NSW source.

Install the `govapi-nsw-planning-readonly` directory as a local skill using your client's installation steps. Keep `SKILL.md`, `LICENSE`, and the `references` directory together. Then configure the MCP server separately.

## Start Core and connect MCP

With Git and Python 3.11 or later, run these commands from the directory where you want to keep the Core checkout. Leave Core running.

```powershell
git clone https://github.com/yellow444/govapi-core.git
cd govapi-core
python serve.py --plugin plugins/au.json --port 8765
```

In another terminal, at the same checkout root, install the bridge in a dedicated environment.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
```

For MCP clients that accept a JSON configuration, merge this entry into your existing `mcpServers` and replace the executable path with the absolute path on your machine.

```json
{
  "mcpServers": {
    "govapi-nsw": {
      "command": "C:/path/to/govapi-core/.venv/Scripts/govapi-mcp.exe",
      "args": ["--core-port", "8765"]
    }
  }
}
```

On macOS or Linux, use `python3 -m venv .venv`, `.venv/bin/python -m pip install .`, and the absolute path to `.venv/bin/govapi-mcp`. Use the same port for Core and MCP. For other client formats, see the [GovAPI MCP guide](https://github.com/yellow444/govapi-core/blob/main/MCP.md).

## Check the connection and try the demo

1. Read `govapi://catalog/countries/AUS` for the Australia service guide. This resource documents the service. It does not check a record. For a catalog-only test, run Core with `python serve.py --port 8765`. Restart it with the Australia plugin before trying the example.
2. Read `govapi://local/capabilities`. With the Australia plugin loaded, look for country `au`, tool `get_provider_status`, and public example `public-example`.
3. Ask the agent: “Use GovAPI MCP to read the public City of Sydney planning example. Show the published stage, the outcome if the response includes one, the check time, and the official source.”
4. To try the Core browser interface directly, open `http://127.0.0.1:8765`, select **Australia** and **public-example**, and click **Check status**. Each read can select a different application.

## Follow a specific public application

Find its Planning Portal number in the [official NSW tracker](https://www.planningportal.nsw.gov.au/map). Use the full number beginning with `PAN-` followed by digits. Create a JSON file outside the checkout and replace the placeholder with that number locally. Keep the mapping file out of Git.

```json
{"au":{"my-application":"<Planning Portal number>"}}
```

Restart Core with the same port and your mapping file. The MCP configuration can stay as it is.

```powershell
python serve.py --plugin plugins/au.json --port 8765 --status-config "C:/path/to/nsw-status-local.json"
```

Ask the agent to read the public NSW development application using the alias `my-application`. See the [NSW country guide](https://github.com/yellow444/govapi-core/blob/main/docs/countries/au/README.md) for how Core matches the record and interprets the returned stage.
