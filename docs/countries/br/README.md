# Brazil · Read one NF-e protocol result

Brazil's official NF-e portal lists state `NfeConsultaProtocolo4` services. The federal contributor manual defines `nfeConsultaNF` as a synchronous consultation of the current NF-e situation, keyed by the 44-digit access key. [Web-service directory](https://www.nfe.fazenda.gov.br/portal/webservices.aspx?AspxAutoDetectCookieSupport=1) · [Official manual, section 4.5](https://www.nfe.fazenda.gov.br/portal/exibirArquivo.aspx?AspxAutoDetectCookieSupport=1&conteudo=nebWFce4X9o%3D)

`adapters/brazil_nfe.py` is a local, read-only importer. Save the raw response from an authorized state SEFAZ client outside Git as `<44-digit-access-key>.xml`; Core requires the exact `retConsSitNFe` root and unique direct `chNFe`/`cStat` fields, then exposes only the documented supported labels `NF-e authorized` (`100`) or `NF-e cancellation registered` (`101`). It rejects DTD/entity declarations, oversized files and checkout-contained directories. It sends no NF-e request and does not claim that a local file is a fresh provider read. The checked-in XML is a placeholder template; substitute a synthetic key only in a runtime test copy.

The state service, certificate and taxpayer authorization are state-specific. The directory publishes endpoints, not anonymous access or a common TEST credential. A free alternative is the open-source [NFePHP sped-nfe](https://github.com/nfephp-org/sped-nfe), but source availability does not grant SEFAZ credentials; its license and state-service terms remain separate.

In the external status mapping, set `{"br":{"my-invoice":"<44-digit access key>"}}`. Start Core and choose **Brazil → my-invoice**, or call `get_provider_status(country="br", alias="my-invoice")` over MCP.

```powershell
$env:GOVAPI_BR_STATUS_DIR = 'C:\Operator\GovApi\br-responses'
python .\serve.py --plugin .\plugins\br.json --status-config 'C:\Operator\GovApi\status.json'
```

The adapter checks XML structure and key correlation, not the SEFAZ XML signature; retain the original signed response for any legal or cryptographic verification.
