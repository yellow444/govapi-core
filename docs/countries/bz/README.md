# Belize · Local cargo manifest preflight

A carrier preparing cargo data for Belize Customs can check the identifiers and totals of one synthetic manifest in GovAPI Core. The check runs in the browser without sending the XML to Core or Customs. Belize Customs describes the carrier's actual import workflow in its **Cargo Manifest XML Message Description**, version 2.0, pages 2–6. The document identifies ASYFCI as the ASYCUDA World client for integration of manifest and degroupage messages. [Belize Customs message description](https://www.customs.gov.bz/download/Manifest%20XML%20Message%20Desc.pdf)

## Run the check

1. Start Core from its checkout with `python serve.py --plugin plugins/bz.json`. Open the displayed local address and select **Belize**.
2. Under **Local cargo manifest preflight**, choose [SYNTHETIC.xml](SYNTHETIC.xml) from this directory. Select **Check identifiers and totals**. The result should report two bills. The example uses an illustrative wrapper and fictional codes. It contains only the sections needed for these checks.
3. Change the second bill's gross mass in a private copy and repeat. The total should disagree until the manifest total is updated. Changing a bill reference to duplicate the other bill's reference should also fail.
4. Keep files and references local. The output gives a bill count or the field to check. This operation creates no Customs registration, Bell notification or MCP case status.

| Local check | What the source documents |
| --- | --- |
| One manifest, at least one bill in this preflight | The manifest message contains one general segment and may include multiple bills. Each selected bill must belong directly to the same message. |
| Manifest key | Pages 3–4 describe a customs office code, a carrier-assigned voyage number and a departure date. The preflight checks widths and calendar date, without consulting a code list. |
| Bill identification | Each bill provides its reference, line number, nature and type. The supported document-nature codes are 22, 23, 24 and 28. GovAPI rejects repeated references or line numbers in this check. |
| Totals | The declared number of bills must match the bill count. The sum of bill-level packages, container counts and gross mass must match the general totals. N18 decimal amounts are compared exactly. |

The implementation accepts UTF-8 XML up to 1 MiB, with unqualified element names and printable ASCII references. The root wrapper name is unconstrained because the reviewed PDF names the data stream without providing a literal root instance. The PDF also covers carriers, ports, traders, goods details, valuation and other fields beyond this preflight. Customs schema validation, code-list admission, degroupage, completeness of an actual filing and the authority's response remain outside this result.

**Existing software and access.** Belize Customs publishes the message description for free. ASYFCI is the documented official alternative for carriers that already generate manifest XML. The [official ASYCUDA launch page](https://www.customs.gov.bz/asycuda.html) describes departmental access. The government links a live Java Web Start client. Its deployment terms, access fees, source-code licence, a public independent Belize-specific client and a no-account TEST endpoint were not verified. GovAPI's local preflight source is included with Core under Apache-2.0. [Customs specification](https://www.customs.gov.bz/download/Manifest%20XML%20Message%20Desc.pdf) · [GovAPI licence](../../../LICENSE)

**Machine evidence.** The running Core served the Belize profile and assets. An offline DOM test opened the normal country panel and selected its local XML input. Two positive cases passed, including an exact decimal quantity beyond ordinary floating-point precision. Eleven negative cases exercised incorrect totals, duplicated identifiers, dates, malformed XML and the file-size limit. The form made zero HTTP requests while checking the file. No Customs host was contacted by the validator.

**Deferred operator check.** A carrier or carrier agent already authorized for the Belize ASYFCI manifest import should confirm access to a separately allocated test environment. Use a Customs-approved synthetic voyage, validate the complete file against the official XSD and code lists if Customs supplies them, and compare the same file's local result with the importer response. Keep the office, voyage, departure date, bill reference and returned Customs registration identifier and timestamp locally. Check whether that identifier can later retrieve a registration state or actual provider notification. A local preflight pass alone supplies none of those outcomes.
