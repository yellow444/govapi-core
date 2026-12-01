# Install the GovAPI MCP bundle

The bundle runs the read-only bridge on the machine hosting your MCP client. It needs a separate, running GovAPI Core on loopback. Core handles provider access and reads any Bell export you connect. The bundle contains the bridge source, its Apache license, the MCPB manifest and a locked Python environment description.

1. Start Core on the same machine. From your Core checkout, run `python serve.py --all-plugins`. The default port is 8765. To use an existing Bell export, also pass `--bell-feed` and its local path. [Core and Bell setup](../../MCP.md)
2. Download `govapi-mcp-0.46.0.mcpb` from the v0.46.0 release and open it in a host that supports the MCPB v0.4 `uv` runtime. Accept the default **Local Core port** or enter the port you chose for Core. On first launch, uv installs the locked Python dependencies. For hosts configured with a stdio command, the wheel installation remains available. [Releases](https://github.com/yellow444/govapi-core/releases) · [Python wheel instructions](../../MCP.md)
3. Before a provider read, run the [catalog-only connection check](../../MCP.md#catalog-only-connection-check). It confirms the bridge can read the country summary, country details and configured Core capabilities without provider credentials or a provider request. For a separate no-account live example, call `get_provider_status(country="dk", alias="public-example")` to read a published Danish parliamentary proposal. With a Bell export connected, call `list_notifications` for the country and local alias you configured. The operator's local Core configuration controls which records are available.

## Build and validate a release

From a clean checkout of the release tag, use Python 3.11 or later. The build uses the standard library. It takes the version from `govapi_mcp/__init__.py`, includes an explicit list of bridge files, and fixes ZIP entry ordering, permissions, timestamps and line endings. Running it again on the same source produces identical bytes.

```sh
python packaging/mcpb/build.py
python -m zipfile -e dist/mcpb/govapi-mcp-0.46.0.mcpb dist/mcpb/inspect
npm exec --yes --package=@anthropic-ai/mcpb@2.1.2 -- mcpb validate dist/mcpb/inspect/manifest.json
```

The build writes the bundle and `dist/mcpb/server.json`. The registry record contains the tagged asset URL, SHA-256 digest, stdio transport, project metadata and release version. If the wheel's Python range or dependencies change, update the runtime project in this directory and refresh its lock from the public index with `uv lock --no-config --default-index https://pypi.org/simple --project packaging/mcpb`. The manifest launches with `uv run --locked`. [MCPB format](https://github.com/modelcontextprotocol/mcpb/blob/main/MANIFEST.md) · [Registry package format](https://modelcontextprotocol.io/registry/package-types#mcpb-packages)

To check the extracted bundle without a desktop client, configure a stdio client with `uv` as its command and the following arguments. Supply the absolute extraction directory as one argument. Start Core separately, then repeat step 3 above.

```text
run --locked --directory "<absolute extraction directory>" mcp_server.py --core-port 8765
```

## Publish a release to the official registry

1. Attach the generated `.mcpb` to the public GitHub Release with its exact build filename, alongside the wheel. The workflow reads the uploaded asset over HTTPS. Build the final assets from the tagged commit.
2. In GitHub Actions, select **Publish to the official MCP Registry** and choose **Run workflow** on `main`. Enter the existing version tag, for example `v0.46.0`. Leave **Publish the verified version** unchecked for a read-only comparison of the public bundle with the tagged source. Both the original actor and any actor rerunning the job must have the repository role `admin` or `maintain`.
3. To submit the listing, run the workflow again with the same tag and check **Publish the verified version**. The OIDC job validates the generated metadata against the official registry and publishes it under `io.github.yellow444/govapi-core`. It verifies the pinned official publisher archive and uses a short-lived GitHub identity. A release tag or push alone never starts this workflow.
4. Read the returned record and compare its version and package hash with the build. Each registry publication needs a unique version. [GovAPI registry versions](https://registry.modelcontextprotocol.io/v0.1/servers/io.github.yellow444%2Fgovapi-core/versions) · [Official GitHub Actions publishing guide](https://modelcontextprotocol.io/registry/github-actions)
