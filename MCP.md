# GovAPI Hub MCP

The local MCP server gives an agent two read-only tools for the configured Germany FIT-Connect TEST organization.

| Tool | Inputs and result |
| --- | --- |
| `get_application_status` | Pass the eight-character reference shown in Core or omit it for the latest application. Returns the transport status and matching event types and timestamps. |
| `list_notifications` | Pass an optional short reference and a limit from 1 to 25. Returns the latest matching entries among the 25 most recent notifications already archived in Bell. Use **Refresh** in Core to sync Bell before reading new events. |

## Setup

1. Start Core and connect the latest Bell checkout for one local organization. [Germany TEST and Bell setup](docs/countries/de/README.md#connect-bell-for-one-test-organization)
2. Install the MCP dependency in a separate Python 3.11+ virtual environment:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements-mcp.txt
   ```

3. Configure your MCP client to launch the server as a local stdio subprocess. Use absolute paths and the port on which Core is running. This example uses the default Core port.

   ```json
   {
     "mcpServers": {
       "govapi-test": {
         "command": "C:/path/to/govapi-core/.venv/Scripts/python.exe",
         "args": ["C:/path/to/govapi-core/mcp_server.py", "--core-port", "8765"]
       }
     }
   }
   ```

4. Ask your agent to check the latest Germany TEST application and show its archived Bell notifications.

The MCP subprocess calls Core over loopback. Core keeps the FIT-Connect credentials, provider IDs and raw receipts on the operator's machine. MCP replies contain only the short Core reference, labels and timestamps. The tool set reads status and the existing Bell archive.
