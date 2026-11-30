# Nauru · Presidential consent to transfer land

A resident who knows a Cabinet Submission number can read the corresponding published Presidential consent in the supported Government Gazette issues. Three different consent notices were verified against the official PDFs. The Cabinet submission number is the docket printed in the Gazette. The issuer's resident-facing application receipt format and its mapping to that docket remain unverified. Consent and publication dates are reported separately. [Gazette No. 77/2022, p. 1](https://www.nauru.gov.nr/media/153379/gazette_77-22.pdf#page=1) · [Gazette No. 77/2022, p. 3](https://www.nauru.gov.nr/media/153379/gazette_77-22.pdf#page=3) · [Gazette No. 145/2021, p. 2](https://www.nauru.gov.nr/media/150229/gazette_145-21.pdf#page=2)

## Filing, public access and notification

- **Filing.** Section 3 of the Lands Act 1976 requires the President's written consent and restricts transfer of freehold to a Nauruan person. The Department of Land Management is the responsible department in the 2026 administrative arrangements. The public sources examined do not establish online intake, applicant receipt format or TEST access. [Lands Act](https://faolex.fao.org/docs/pdf/nau35502.pdf#page=2) · [Administrative Arrangements Order](https://ronlaw.gov.nr/assets/docs%2Flaws%2F2026%2FAdministrative%20Arrangements%20%28No%202%29%20Order%202026.pdf#page=11)
- **Free manual lookup.** Open the Gazette without signing in or paying, then find the printed docket in the relevant issue. RONLAW also provides free gazette browsing. An official status API and open-source government client remain unverified. The Core reader is Apache-2.0. [Government Gazette](https://www.nauru.gov.nr/government-information-office/government-gazette.aspx) · [RONLAW](https://ronlaw.gov.nr/docs/) · [GovAPI licence](../../../LICENSE)
- **Notification.** The source verifies public publication. Applicant-specific delivery and an ongoing organization watch remain unverified. Bell is unavailable for this profile.

## Read the decision in Core

Install the Core PDF dependency in the active environment with python -m pip install pypdf. Save an alias file outside the repository. The selector is the issue in number/year form, a pipe, and the Cabinet Submission number as printed. Supported issues are 77/2022 and 145/2021. Replace the illustrative docket with the number from the Gazette.

    {"nr":{"my-consent":"77/2022|1/2022"}}

Start the plugin and point it to your local alias file.

    python serve.py --plugin plugins/nr.json --status-config ../private/nr-status.json

In MCP, call get_provider_status with country nr and your local alias. Core downloads the selected issue from its fixed government URL. The docket and alias stay local. The result contains dates and a link to the page. A missing, ambiguous or unsupported reference cannot establish a decision.
