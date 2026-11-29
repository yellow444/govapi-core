# Egypt · ETA eInvoicing

The Egyptian Tax Authority provides an e-invoice submission API, processing status and a callback for registered recipient systems. Core reads the overall status of an existing PreProd invoice batch for the submitting ERP. The batch may contain documents issued to different receivers. [Get Submission](https://sdk.preprod.invoicing.eta.gov.eg/einvoicingapi/09-get-submission/) · [Integration practices](https://sdk.preprod.invoicing.eta.gov.eg/integrationpractices/)

## Read a PreProd batch

1. Use an ERP registered for the taxpayer in PreProd, or an authorized intermediary that submitted the batch on its behalf. The taxpayer administrator manages ERP access in the ETA portal. Follow the agency's instructions for trusting its PreProd certificate in your test runtime. [Onboarding](https://sdk.preprod.invoicing.eta.gov.eg/start/) · [PreProd environment and certificate](https://sdk.preprod.invoicing.eta.gov.eg/faq/)
2. Get a token for the submitting ERP from the PreProd identity service. Set `GOVAPI_EG_STATUS_TOKEN` in Core's local process environment. Reuse the token until expiry and restart Core with a fresh token when necessary. [Taxpayer system login](https://sdk.preprod.invoicing.eta.gov.eg/api/01-login-as-taxpayer-system/)
3. Map a neutral alias under `eg` to the submission identifier returned to your ERP for an existing synthetic PreProd invoice batch. Keep the status configuration outside the checkout. [Core setup](../../../README.md#read-authorized-provider-status)
4. Start Core with `--plugin plugins/eg.json --status-config <absolute-local-file>`. Select **Egypt**, choose the alias and click **Check status**. Core requests one document on the first page, matches the returned submission UUID, and exposes only the overall processing state, which can be in progress, valid, partially valid or invalid. ETA can withhold retrieval from profiles subject to its ERP retrieval restriction. [Get Submission](https://sdk.preprod.invoicing.eta.gov.eg/einvoicingapi/09-get-submission/)

## Free software and public code

The authority publishes integration documentation and a Postman setup. ASET is an independent Apache-2.0 .NET library for the Egyptian e-invoicing API. [Official integration resources](https://sdk.preprod.invoicing.eta.gov.eg/faq/) · [ASET source](https://github.com/AhmedSuror/ASET)

## Verification

The Core route was exercised with local synthetic batch responses. A provider run requires the registered submitter's PreProd token, permission to retrieve the batch and an existing submission identifier.
