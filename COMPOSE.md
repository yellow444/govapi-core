# Run the public GovAPI catalog with Docker Compose

Install Docker Desktop with Linux containers on Windows or macOS, or Docker Engine with the Compose plugin on Linux. Start Docker and check that `docker compose version` works. Clone this repository and run the commands from its root. The first build downloads Python and the MCP dependencies. The host needs no Python installation.

## Windows

In PowerShell, start Core and check the catalog.

```powershell
.\scripts\catalog.ps1 start
.\scripts\catalog.ps1 check
```

For a client that accepts a command and arguments, use `powershell.exe` or `pwsh` with these arguments. Replace the path with the absolute path to your checkout.

```json
["-NoProfile", "-File", "C:\\src\\govapi-core\\scripts\\catalog.ps1", "mcp"]
```

## macOS and Linux

```sh
sh scripts/catalog.sh start
sh scripts/catalog.sh check
```

Use `/bin/sh` as the client command with these arguments. Replace the path with your checkout.

```json
["/home/user/govapi-core/scripts/catalog.sh", "mcp"]
```

## Verify and stop

Leave Core running while the client is connected. Each client starts a separate MCP process over stdio in the Core container. Both processes use the same loopback interface. The container has no external network, published ports, mounted credentials or provider profiles.

Read `govapi://catalog/countries`, then `govapi://catalog/countries/NIC`. The CNRCST submission has `source_only` evidence. The resource `govapi://local/capabilities` should return an empty country list. The check command reads these same resources with the bundled MCP client.

For clients that can launch Docker directly, use `docker` with the following arguments after starting Core.

```json
["compose", "-p", "govapi-catalog", "-f", "/absolute/path/to/compose.yaml", "exec", "-T", "core", "govapi-mcp", "--core-port", "8765"]
```

Disconnect the client and run `.\scripts\catalog.ps1 stop` on Windows or `sh scripts/catalog.sh stop` on macOS and Linux. For configured reads, see [local MCP setup](MCP.md).
