# KSeF TEST adapter (isolated)

This is an intentionally separate human-operated CLI. It does not register a Core plugin, change `serve.py`, UI or MCP configuration, and does not touch Poland's e-Doręczenia adapter.

The CLI uses the official CIRFMF C# SDK source at immutable commit [dcea0984ac71f6971a6a583f39116d64c8cdff7c](https://github.com/CIRFMF/ksef-client-csharp/tree/dcea0984ac71f6971a6a583f39116d64c8cdff7c). The upstream repository is MIT licensed. The FA(3) XML fixture is a public-test template derived from that SDK's `KSeF.Client.Tests.Core/Templates/invoice-template-fa-3.xml`; optional contact, bank and registry values are removed, and the remaining identity/customer fields are fictional or `#nip#`, `#buyer_nip#`, `#buyer_customer#` and `#invoice_number#` placeholders. `run.ps1` checks out that commit into a temporary directory and builds this CLI outside the SDK repository.

## Safety boundary

- TEST host is hard-coded in the CLI. It refuses DEMO and production hosts.
- `send` creates one fresh checksum-valid random synthetic NIP pair and one fictional FA(3) invoice, authenticates with a TEST-only self-signed certificate, submits it, closes the session, reads the resulting invoice status and downloads/parses its UPO.
- `read` reads only a locally saved summary, emits a fixed redacted field set, and never queries arbitrary IDs. Raw UPO XML and signing material stay outside Git.
- No send tool is exposed through MCP.

The summary contains only redacted booleans, operation names, form code, environment and UTC timestamp. It intentionally excludes NIP, session reference, invoice reference, KSeF number, tokens, certificate material and invoice content. The raw UPO is saved beside the summary as `upo-latest.xml`; keep that directory protected and outside Git.

PowerShell usage:

    pwsh ./run.ps1 send -LocalSummary C:\protected\ksef\summary.json
    pwsh ./run.ps1 read -LocalSummary C:\protected\ksef\summary.json

The first send requires .NET 10 SDK, Git and network access to the official TEST host, and must receive a fresh protected `-LocalSummary` path outside this checkout; the CLI also refuses an existing summary or `upo-latest.xml`. This prevents overwriting an earlier operation. `read` can inspect an explicitly supplied saved summary without SDK/network access.

## Upstream notice

The copied FA(3) fixture is derived from the pinned CIRFMF repository's `KSeF.Client.Tests.Core/Templates/invoice-template-fa-3.xml`. The upstream `LICENCE.txt` notice is reproduced here as required by its MIT terms:

    Copyright (c) 2025 Ministerstwo Finansów

    Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:
    The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.
    THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
