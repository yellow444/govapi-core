# Ethiopia · Track a receipt-book order

A business waiting for preprinted receipt books can look up the print status of its order on the Ministry of Revenues website. Core reads one selected order. A separate system, EIMS, registers individual electronic invoices and assigns an invoice registration number (IRN). [Ministry receipt-order form](https://www.mor.gov.et/qr) · [EIMS registration and access](EIMS.md)

## Find your order

1. Open **Verification Search**. Enter the business's main TIN and select **Search**. The ministry form also accepts sub-TINs. The Core reader supports the ten-digit main TIN. The public search worked without payment or an account. [Search receipt orders](https://www.mor.gov.et/qr) · [Ministry walkthrough in Amharic](https://www.youtube.com/watch?v=t0l04iagScA)
2. Copy the full taxpayer name exactly as returned, including Amharic characters. In **Receipt Orders**, find the order number and the **From** and **To** serials. Keep leading zeros on serials. Check the status in that row. **Printed** and **Not Printed** describe the printing of this order. Collection, delivery and the registration of an individual sale require separate evidence.
3. Save the private configuration outside both repositories. Use the format `main TIN|full returned taxpayer name|order number|from-to`. Replace all four fields below with your own values. Give each order a local alias.

   ```json
   {"et":{"my-order":"9999999999|Example Manufacturing PLC|42|0001-0099"}}
   ```

4. From Core, run `python serve.py --plugin plugins/et.json --status-config ../private/et-status.json`. Open the URL, choose **Ethiopia**, select **my-order** and click **Check status**. From the matching MCP bridge, call `get_provider_status` with `{"country":"et","alias":"my-order"}`. The bridge returns the status, environment, source link and retrieval method. [MCP setup](../../../MCP.md)

Core makes the same HTTPS GET as the ministry's public form to `www.mor.gov.et/website-api/invoices/{TIN}`. The server receives the TIN and returns the taxpayer name and a list of orders. Core checks that name, requires exactly one row with the matching order number and serial range, and reads its explicit status. An empty, unfamiliar or duplicate result raises an error. This website interface has no verified external developer contract or service-level commitment.

## Observe a change with Bell

From Bell, run the following command using the port shown by Core at startup.

```text
python bell.py --public-case et --reference my-order --organization my-office --environment prod --core-port 8765 --db ../private/et-bell.sqlite --output ../private/et-feed.json
```

Repeat the command when you want to check again. Bell records the time your organization first saw each distinct status for that order. A repeated observation adds zero items. If the order was already printed on the first read, Bell only records **Printed**. The ministry does not provide a printing or dispatch time in this read. Keep a separate archive for each order. Restart Core with the same configuration and `--bell-feed ../private/et-feed.json`. In your MCP client call `list_notifications` with `{"country":"et","reference":"my-order"}`.

Two different orders under one publicly identified business yielded **Printed** and **Not Printed** in the ministry's live response. These observations establish both labels on real orders. A change of status over time for the same real order remains with its holder to confirm. The taxpayer name, TIN, order number and serials stay out of public outputs and Git. The ministry's source-code and data-reuse licences are unconfirmed. Core and Bell are Apache-2.0. [Holder queue](../../project/HUMAN_TEST_QUEUE.md) · [Core](https://github.com/yellow444/govapi-core) · [Bell](https://github.com/yellow444/govapi-bell)
