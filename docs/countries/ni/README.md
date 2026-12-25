# Nicaragua: VUCEN export permit workflow

For public notice publication dates and corrections, see [La Gaceta publication status](LA_GACETA.md).

## Scope and evidence level

This guide covers one operation: a regulated export that requires a Commission for the Registration and Control of Toxic Substances (CNRCST) permit linked to a VUCEN export procedure. VUCEN's Export System also handles permits from other agencies; their requirements are outside this guide.

Evidence reviewed on 2026-12-01 consists of VUCEN's public export instructions, its CNRCST procedure, exporter manual, FAQs, and Law No. 1147 as published in *La Gaceta*. This is **official-document verification only**. No account was used, no case or payment was submitted, no email was observed, and no VUCEN TEST transaction was available to this review. The portal's public QR verifier requires an already issued document code and displays a CAPTCHA; no code was available, so no document lookup was attempted.

## Who can use the service

VUCEN says online user registration and credentials are free. Its credential instructions request the VUCEN use-and-conditions form and the legal representative's identity document. The exporter must be enrolled and its account authorized for the relevant procedure. Account approval, role assignment, and the precise CNRCST eligibility conditions were not observed live.

The VUCEN Export System integrates review and authorization by CNRCST and other agencies. Its FUE export document covers Nicaraguan-origin goods going outside Central America and certain non-regional goods going to a Central American destination; VUCEN states that an FUE is valid for 30 calendar days.

## Submit a CNRCST permit

VUCEN's posted CNRCST procedure says to add the suggested CNRCST permit in the export case's **Requirements** tab before calculating the VUCEN payment. Pay the VUCEN charge and generate the separate CNRCST payment order. The procedure says the CNRCST permit is payable only through LAFISE Bancanet 3.0. If the exporter lacks Bancanet access, it directs the exporter to process the permit in person at CNRCST and not to link the suggested document in VUCEN.

For the online route, the exporter completes the permit's technical fields in **Requirements** and requests authorization. After approval, the exporter can complete the export procedure and must collect the CNRCST permit in person from CNRCST, according to the posted instructions.

## Status and notification

The VUCEN exporter manual (cover dated October 2024) distinguishes the requirement status from the parent export case status. After the exporter requests authorization, the CNRCST requirement is shown as `Remitido`; after authorization, it is shown as `Aprobado`. The manual's illustrated parent case advances separately to `Requisitos Completados`. These are documented interface states, not a live observation of a current case.

The manual says VUCEN emails an authorization notice to the address in the exporter's profile. It also documents an **Avisos** area for the in-system message history. Rejection notices and their reason may be sent by email in the relevant agency workflow. No real notification was received or checked in this review.

## Fees, free access, and public verification

Law No. 1147, Article 11 (2023), lists VUCEN's export-procedure charge by FOB invoice value: CA$10 through US$5,000; CA$20 for US$5,001–20,000; CA$25 for US$20,001–40,000; CA$30 for US$40,001–70,000; CA$35 for US$70,001–110,000; CA$40 for US$110,001–200,000; and CA$45 above US$200,000. It lists CA$10 for a sample with no commercial value and a separate CA$5 platform-use charge. These listed rates are converted to NIO at the official Central Bank of Nicaragua rate on the transaction date. The VUCEN notices page, reviewed on 2026-12-01, still lists a `Tasas por Servicios 01-2023` notice; no later VUCEN service-rate notice was identified there. The law also preserves charges set by participating agencies. **These VUCEN charges are not the complete CNRCST permit price.** CNRCST's procedure generates a separate payment order; no current public CNRCST amount was found in the reviewed materials. The live order or current agency schedule must establish that amount. No claim is made that the in-person route is free.

VUCEN says user registration and credential issuance are free. It also publishes a QR verifier for already issued export documents, including CNRCST permits. The verifier checks a supplied document code and is not documented as a pending-case tracker or an alternative filing channel. The public page does not state a fee; this review did not use the verifier.

The official service materials reviewed did not publish an external filing/status API, a VUCEN source-code repository or licence, or a supported third-party client. This is a bounded search result, not a claim that no private or unpublished integration exists. No free service identified here replaces submitting and obtaining a regulated permit.

## Evidence needed for the next verification

An exporter authorized for CNRCST and holding an existing export case can verify the current workflow without creating a new transaction: compare the case's parent state with its CNRCST requirement state; record whether the authorization notice appeared in the registered mailbox and **Avisos**; and inspect the actual generated CNRCST payment order and its date. If the permit is already issued, the exporter can use its QR verifier. Share only redacted evidence: remove the RUC, case and permit numbers, invoice, product details, QR code, email address, and payment identifiers. Do not send the QR image or full receipt into public Git.

To assess machine access, the exporter's authorized integration lead or VUCEN administrator would need to confirm an approved external interface and its access terms. Until that is documented, the catalogue records portal submission and status as account-bound, with no supported external API.

## Official sources

- [VUCEN Export System and FUE](https://web.vucen.gob.ni/exportaciones/)
- [CNRCST permit procedure](https://web.vucen.gob.ni/wp-content/uploads/2024/06/CUAL-ES-EL-PROCEDIMIENTO-PARA-GESTIONAR-PERMISO-DECOMISION-NACIONAL-DE-REGISTRO-Y-CONTROL-DE-SUSTANCIAS-TOXICAS-CNRCST.pdf)
- [VUCEN exporter manual (October 2024)](https://web.vucen.gob.ni/wp-content/uploads/2025/02/Manual-del-Exportador-del-Sistema-Exportaciones-VUCEN.pdf)
- [Law No. 1147 in *La Gaceta*, Article 11](https://web.vucen.gob.ni/wp-content/uploads/2023/06/Ley-1147-Creadora-de-la-Ventanilla-unica-de-Comercio-Exterior-de-Nicaragua-2023.pdf#page=4)
- [Free user registration FAQ](https://web.vucen.gob.ni/wp-content/uploads/2025/09/CUALES-SON-LOS-REQUISITOS-PARA-REGISTRARSE-COMOUSUARIO-ANTE-VUCEN.pdf)
- [Free credential FAQ](https://web.vucen.gob.ni/wp-content/uploads/2025/04/Como-obtener-credenciales-para-realizar-tramites-en-linea.pdf)
- [VUCEN's public QR-verification description](https://web.vucen.gob.ni/consulta-de-documentos-qr/)
- [VUCEN notices, including the listed 2023 service-rate notice](https://web.vucen.gob.ni/avisos/)

## Matching an authorization message

The [VUCEN MINSA reviewer manual](https://web.vucen.gob.ni/wp-content/uploads/2022/04/MANUAL-MINSA-MODULO-EXPORTACIONES-ROL-REVISOR.pdf#page=7) illustrates an authorization message with a procedure number, requirement type, registration date and message timestamp. Its example concerns MINSA. For CNRCST, check whether the exporter's own notice contains the same fields before using them to correlate a message with an export case. For Bell, keep the parent case and individual requirement distinct and record the time the message was first observed separately from its sent time.

[VUCEN notice 05-2024](https://web.vucen.gob.ni/wp-content/uploads/2023/06/Aviso-05-2024-Lectura-de-QR.pdf#page=2) describes reading a QR code with a phone and checking the verification code. Keep the document and its contents private. The reviewed public materials provide no test QR or API contract for automated verification.
