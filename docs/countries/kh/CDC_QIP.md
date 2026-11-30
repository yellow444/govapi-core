# Cambodia · Follow an investment application and check its certificate

The Council for the Development of Cambodia (CDC) uses **cdcIPM** for Qualified Investment Project (QIP) applications. An investor can follow the application in cdcIPM. A recipient of an issued certificate can check the document using the national verifier. [CDC investor manual](https://file-pub.cdc.gov.kh/api/v2/asset/cdcIPM_web/files/cdcIPM_Investor_Manual_v1.1.5.pdf) · [CDC announcement and official sample documents](https://file-pub.cdc.gov.kh/api/v2/asset/cdcIPM_web/files/cdcIPM_e_Signature_and_e_Stamp_Announcement_and_Sample_Docs_20250718.pdf)

## Follow an application

1. The investor registers an account and verifies their phone number or email. In **Application**, a new filer completes the project information and attachments, confirms the generated form and completes the payment step. The manual describes forwarding the application to officials after successful payment. A returning filer can open the existing case. [Investor manual, printed pages 3–10 and 25–30](https://file-pub.cdc.gov.kh/api/v2/asset/cdcIPM_web/files/cdcIPM_Investor_Manual_v1.1.5.pdf)
2. Select the application to review its tracking history and comments. CDC describes a status-tracking page reached by scanning the QR on the application material. Someone who has that QR may be able to view the case, so keep it private. The account also has in-app notifications and an optional Telegram channel. [Investor manual, printed pages 31–35](https://file-pub.cdc.gov.kh/api/v2/asset/cdcIPM_web/files/cdcIPM_Investor_Manual_v1.1.5.pdf)
3. Identify the document from its stage. CDC describes an official notification after preliminary review (step 2 of 13), a stamped company statute at step 3 and a mission letter at step 5. The QIP certificate and QIP letter are generated on final approval at step 13. A person confirming delivery should check the actual message for the corresponding case and recipient. [Investor manual, printed pages 36–37](https://file-pub.cdc.gov.kh/api/v2/asset/cdcIPM_web/files/cdcIPM_Investor_Manual_v1.1.5.pdf)

## Try the issuer’s public sample

1. Open CDC’s official sample package. The English cover on PDF page 4 describes the examples. Page 5 is a bilingual QIP registration certificate showing dotted placeholders for the company and registration number. This is a demonstration document shared by the issuing authority. [CDC sample package](https://file-pub.cdc.gov.kh/api/v2/asset/cdcIPM_web/files/cdcIPM_e_Signature_and_e_Stamp_Announcement_and_Sample_Docs_20250718.pdf#page=5)
2. Follow the VERIFY link embedded in the sample certificate. The destination is **verify.gov.kh**. The official page rendered the Khmer status **ឯកសារមានសុពលភាព** (document valid) and named the Council for the Development of Cambodia as issuer. In the rendered certificate the **Certificate** field read **Qualified Investment Project (sample)**, and the company matched the dotted placeholder on the PDF. Pages 5 and 9 of the package embed the same verification link. [CDC sample package](https://file-pub.cdc.gov.kh/api/v2/asset/cdcIPM_web/files/cdcIPM_e_Signature_and_e_Stamp_Announcement_and_Sample_Docs_20250718.pdf)
3. For an issued document you are authorized to verify, compare the issuer, document type, company and registration details with your original. Keep its QR link and key local. If verification stops at a browser security check, record the result as unavailable. CDC published its sample openly; a live investor’s case history and notifications require their own authorization. [Government verifier](https://verify.gov.kh/verify)

The sample was checked on 30 November 2026 in an ordinary browser without a taxpayer or investor account. This check confirms what Verify reported for CDC’s example. An application submission in TEST, a school diploma result and delivery of a notification to an actual investor require separate evidence.

## Read the saved verification result with Core

1. Download CDC's original PDF. On page 5, follow the verification link in a browser. Wait until both the green verdict and the certificate table have appeared. The tested view shows the verdict and issuer in Khmer and the certificate fields in Khmer and English.
2. Save the verified page as a **single-file MHTML web archive**, including the rendered certificate frame. A Chromium browser with **Webpage, Single File** in its Save As dialog can create this format. Keep the original PDF and MHTML in a private folder outside either checkout. Both may contain a verification key and the full document.
3. Install `pypdf` and `beautifulsoup4` in Core's Python environment. In PowerShell, edit the three paths below and run the commands. They create digest-named copies and a private alias map alongside the originals. The page number is the one-based PDF page containing the certificate.

```powershell
$env:GOVAPI_KH_EVIDENCE_DIR = 'C:\private\qip'
$original = 'C:\private\qip\cdc-sample.pdf'
$capture = 'C:\private\qip\verification.mhtml'
$pdf = (Get-FileHash -LiteralPath $original -Algorithm SHA256).Hash.ToLowerInvariant()
$web = (Get-FileHash -LiteralPath $capture -Algorithm SHA256).Hash.ToLowerInvariant()
Copy-Item -LiteralPath $original -Destination (Join-Path $env:GOVAPI_KH_EVIDENCE_DIR "$pdf.pdf")
Copy-Item -LiteralPath $capture -Destination (Join-Path $env:GOVAPI_KH_EVIDENCE_DIR "$web.mhtml")
$map = Join-Path $env:GOVAPI_KH_EVIDENCE_DIR 'cases.json'
$selection = @{kh = @{'my-certificate' = "sample|$pdf|5|$web"}}
[IO.File]::WriteAllText($map, ($selection | ConvertTo-Json), [Text.UTF8Encoding]::new($false))
python serve.py --plugin plugins/kh.json --status-config "$map" --port 8765
```

4. Open Core at `http://127.0.0.1:8765`, select **Cambodia**, select **my-certificate** and check its status. Core matches the original linked verification page, the saved national verdict and issuer, the linked renderer, and its certificate, company and registration fields. The expected public result is **Verify marked the CDC sample QIP certificate valid**. A capture from a checkpoint or a different document cannot produce that result.
5. From the Bell checkout, record the observation for one organization. Repeat the command with the same files to confirm that Bell adds one observation on the first read and zero on the second.

```powershell
python bell.py --public-case kh --environment prod --organization office --reference my-certificate --core-port 8765 --db C:\private\qip\bell.sqlite --output C:\private\qip\feed.json
```

6. Restart Core with the same alias map and add `--bell-feed C:\private\qip\feed.json`. In a connected read-only MCP client, call `get_provider_status` with country `kh` and alias `my-certificate`, then `list_notifications` with country `kh` and reference `my-certificate`. Bell timestamps the first local reading of that saved result. For a refreshed verification use a separate alias, database and feed. [MCP setup](../../../MCP.md)

The public sample passed Core, Bell and the installed MCP bridge. Core reads the retained browser result offline. Its digest detects a change after selection. The authority’s current verdict requires a fresh visit to the original verification link.

## Deferred field check for an authorized certificate holder

The `issued` path has synthetic coverage. An investor or their authorized representative can check whether their issued form uses the same layout. Using their original PDF and its own saved verification page, they can replace `sample` with `issued` in the alias selection and replace `5` with the certificate’s page number. Use a fresh alias, database and feed. The reader requires the English certificate type **Qualified Investment Project** and an exact company and registration match in both artifacts. A different layout or missing field leaves the result unavailable. Report whether the fields matched and whether Bell retained one observation after restart. Keep the documents, identifiers and keyed link local. [Human test queue](../../project/HUMAN_TEST_QUEUE.md)
