# Tanzania · Public procurement appeals

An appellant or a member of the public can check whether the Public Procurement Appeals Authority (PPAA) lists an appeal and still links the selected original decision. Access to the published decisions is free. The authority instructs readers to select a list year and search for the case. Core reads that register and verifies the PDF against the copy you selected. A case's fiscal year can differ from the year of the list. [Appeals register](https://www.ppaa.go.tz/appeals) · [Official decision lookup instructions](https://www.ppaa.go.tz/howdois/how-to-find-appeals-authority-decisions)

## Follow an appeal

1. Select a fiscal-year list in the register. Locate the full appeal case number, verify the parties and download the original PDF. Keep it outside the checkout. Open the decision to verify it belongs to your case. The portal also lists applications in a separate register.
2. Compute the SHA-256 checksum of that exact download. In PowerShell, run `(Get-FileHash -Algorithm SHA256 -LiteralPath ".\decision.pdf").Hash.ToLowerInvariant()`. On Linux, run `sha256sum decision.pdf`.
3. Create a private JSON file outside Git with an entry under `tz`. Set your own alias to a string in the format `LIST-START-LIST-END|CASE-NUMBER/CASE-START-CASE-END|SHA256`. Use four digits for both years in each fiscal period and a lowercase 64-character checksum.

   ```json
   {"tz": {"my-appeal": "<list fiscal year>|<number>/<case fiscal year>|<lowercase PDF checksum>"}}
   ```

4. Run `python serve.py --plugin plugins/tz.json --status-config "<absolute configuration path>"`. Choose **Tanzania**, select the alias and click **Check status**. A match returns **Appeal decision listed in PPAA register**. A replaced PDF or ambiguous row requires another look at the register. The result carries no inferred ruling or decision date.
5. From the Bell checkout run `python bell.py --public-case tz --reference my-appeal --organization local-office --environment prod --db "<local database>" --output "<local feed>"`. Add `--core-port` if Core uses a custom port. Restart Core with the same configuration plus `--bell-feed "<local feed>"`. A bot can call `get_provider_status` and `list_notifications` with the same alias. Bell timestamps its first observation and deduplicates repeats. [MCP guide](../../../MCP.md)

## Filing, notification and free alternatives

The authority describes an appeal procedure for aggrieved tenderers. This reader uses the decision register. A provider filing API, an applicant delivery callback and a public TEST grant were not confirmed in the material reviewed. The government register already provides free searches and downloads. The cited portal identifies its government operator. We found no public source release for this instance or separate open-data licence for the decisions. [PPAA appeal procedure](https://www.ppaa.go.tz/faqs/how-to-appeal) · [Decision lookup](https://www.ppaa.go.tz/howdois/how-to-find-appeals-authority-decisions)

## Evidence

An automated read on 30 November 2026 matched one appeal and its original PDF in each of two official editions, FY 2025–26 and FY 2026–27. No applicant account was needed.

**Deferred operator check.** An appellant or authorized representative with the original decision and its service record can compare the case number, ruling, signature date, and how and when the authority served it. Record the result under a local alias. Retain the original correspondence privately. [Human test queue](../../project/HUMAN_TEST_QUEUE.md)
