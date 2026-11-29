# GovAPI Hub MCP

The local MCP server gives an agent read-only access to the configured country adapters.

| Tool | Inputs and result |
| --- | --- |
| `get_application_status` | Pass the eight-character reference shown in Core or omit it for the latest application. Returns the transport status and matching event types and timestamps. |
| `list_notifications` | Defaults to `country="de"`. An optional short reference selects events among the 25 most recent German TEST notifications in Bell. For `gb` or `ca`, an optional local alias selects observed delivery states from the connected Notify export. `observed_at` records the first time Bell saw that state. Set `limit` from 1 to 25. [Connect a Notify archive](README.md#show-notify-delivery-in-bell) |
| `get_provider_status` | Pass `country` and a local `alias` for a provider configured in Core. Returns the status kind, current status, and available milestones. |

For `fr`, `cz`, `fi` and `sk`, `list_notifications` reads the operator's connected Bell export and returns the provider event name and timestamp for each matching local alias. [Connect a provider event archive](README.md#archive-dated-provider-events)

For `ie`, `is`, `mu` and `sg`, the tool reads the matched outcome of a receipt imported by the operator. `observed_at` is the time Bell first saw that outcome for the alias. [Import a local receipt](README.md#read-a-previously-obtained-receipt)

## Install and connect a bot

GitHub distributes the source. Each operator runs Core and the MCP bridge on the same machine. The bot's MCP client starts the bridge over stdio. This works on a workstation or on the bot operator's own server.

For a reproducible installation, clone Core with `git clone --branch v0.4.0 https://github.com/yellow444/govapi-core.git`. Use the matching `v0.4.0` tag in Bell when connecting an archive. The MCP handshake reports the bridge version.

1. Clone Core and start it with your organization's provider configuration. For German transport events, connect the Bell archive for that organization. Leave Core running. [Provider setup](README.md#read-authorized-provider-status) · [Germany TEST and Bell setup](docs/countries/de/README.md#connect-bell-for-one-test-organization)
2. From the root of the Core checkout, install the bridge in a dedicated Python 3.11+ environment. On Windows:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install .
   .\.venv\Scripts\govapi-mcp.exe --help
   ```

   On Linux or macOS, use `python3 -m venv .venv`, `.venv/bin/python -m pip install .` and `.venv/bin/govapi-mcp --help`. The installed command runs from any working directory.

3. Configure the MCP client to start that executable. Use the absolute path on the bot host and Core's local port. For clients that use a JSON server configuration:

   ```json
   {
     "mcpServers": {
       "govapi-test": {
         "command": "C:/path/to/govapi-core/.venv/Scripts/govapi-mcp.exe",
         "args": ["--core-port", "8765"]
       }
     }
   }
   ```

4. Open the client's tool list and look for `get_application_status`, `list_notifications` and `get_provider_status`. With a configured Germany TEST case, ask the agent to read the latest application's status and show the Bell notifications for the same short reference.

The MCP subprocess calls Core over loopback. Core keeps provider credentials, IDs and raw receipts on the operator's machine. The Germany tools return short Core references, labels and timestamps. The provider tool returns the country, status type, status and available milestones.

To use `get_provider_status`, [configure an authorized provider in Core](README.md#read-authorized-provider-status). Allow-list this tool in the MCP host if it only exposes selected tools. Provider references are resolved in Core from operator-defined aliases.

For example, ask the agent to read the status of the authorized French dossier with the local alias `pilot-dossier`. That alias is configured by the operator.
