# Armenia · returned receipts in an SRC cash-register session

The State Revenue Committee documents `getReturnedReceiptInfo` for a receipt associated with a return. The inputs are the registered cash-register number, its next session sequence and the receipt number. A successful reply includes the returned amounts, timestamp and line items. The Core plugin provides the setup guide and a local demo. [SRC integration manual, pp. 26–29](https://src.taxservice.am/storage/menu_contents_144/uc_hhpek_electronic_HDM_integration_manual_11_2024_6734a3be6964d.pdf)

1. A participating operator needs an SRC-registered TEST register, access to its test network and certificate setup, and an established encrypted session.
2. Choose one synthetic returned receipt from that register. The connected POS must supply the next sequence in its session. Coordinate with that POS before making a request.
3. Keep the full original request and its corresponding reply inside the operator's system. Confirm the return data against the expected receipt and record which fields establish the match. This is the prerequisite for a future one-organization reader.

The guide records the published contract. GovAPI has no authenticated SRC run for this operation. Pricing and the availability of a free client for this exact register-bound lookup remain unconfirmed.
