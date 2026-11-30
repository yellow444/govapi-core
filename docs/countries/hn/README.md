# Honduras · Did the Commission acknowledge a merger notification?

The Comisión para la Defensa y Promoción de la Competencia (CDPC) publishes resolutions on merger notifications by economic operators. Some decisions explicitly acknowledge the advance notification in their first order. A filer or adviser can check that milestone without signing in. The free alternative is the Commission's annual register and original PDFs. [Commission register and procedure](https://cdpc.hn/?page_id=2282)

## Check one resolution in Core

1. Under **Resoluciones de concentraciones económicas**, open the annual group. Copy the complete **Expediente** and the PDF link on the party name in the same row. Select the specific resolution you need. One expediente can appear in more than one publication. [Official register](https://cdpc.hn/?page_id=2282)
2. Save a UTF-8 configuration outside the checkout. Replace the placeholders with the uppercase expediente and the full `https://cdpc.hn/wp-content/uploads/…` PDF link. It may contain names. Keep both values local.

   ```json
   {"hn":{"my-merger":"<expediente>|<official PDF URL>"}}
   ```

3. Install Poppler (`pdfinfo` and `pdftoppm`) and Tesseract with the Spanish language file on the machine running Core. Put the executables on its PATH. Check `pdfinfo -v`, `pdftoppm -v` and that `tesseract --list-langs` includes `spa`. On Debian or Ubuntu the packages are `poppler-utils`, `tesseract-ocr` and `tesseract-ocr-spa`. On Windows use your trusted distribution of Poppler and Tesseract. Processing runs locally. [Poppler](https://poppler.freedesktop.org/) · [Tesseract installation](https://tesseract-ocr.github.io/tessdoc/Installation.html)
4. Run `python serve.py --plugin plugins/hn.json --status-config "<absolute mapping path>"` from the Core checkout. Select **Honduras**, select the alias and choose **Check status**. A connected MCP client can call `get_provider_status(country="hn", alias="my-merger")`.
5. **Commission acknowledged merger notification** means the Commission explicitly treated the transaction as notified in the first operative order of this resolution. Consult subsequent orders for conditions, substantive approval or prohibition. To establish when the original filing occurred or the decision reached the applicant, consult that party's receipt or service record. [Official filing requirements](https://www.cdpc.hn/wp-content/uploads/2024/11/Requisitos-para-la-notificacion-de-Concentracion-Economica-previa-obligatoria.pdf)

Core reads the official JSON register and requires the expediente and document link to occur together in exactly one annual row. It retrieves the original PDF, checks the Commission heading and administrative expediente on page one, and looks for the acknowledgment within the operative section ending in an instruction to notify. The reader supports PDFs up to 8 MiB and 2–60 pages. It checks up to the final five pages. Unfamiliar wording, a different expediente or an unreadable scan produces an unavailable result. Repeat reads verify the source and digest again and reuse the recognition result for identical bytes while Core is running. [Public catalogue JSON](https://cdpc.hn/index.php?rest_route=/wp/v2/pages/2282&_fields=id,link,content.rendered)

## Observe the acknowledgment in Bell

With Core running, use a directory outside both checkouts for your organization's Bell database and feed. Substitute Core's actual port.

```sh
python bell.py --public-case hn --reference my-merger --organization local-office --environment prod --core-port 8765 --db "<local-directory>/hn.db" --output "<local-directory>/hn-feed.json"
```

Restart Core with the original arguments and `--bell-feed "<local-directory>/hn-feed.json"`. Open **Notifications** or call `list_notifications(country="hn", reference="my-merger")`. Bell records the organization's first observation for the specific case and original. Repeated reads retain one observation. A different original requires a fresh alias. The organization can compare its own private receipt with the publication later.

## Access and reuse

The Commission publishes the requirements for the notifying economic operators. A public software submission interface, TEST service and applicant notification API remain unconfirmed. The public lookup is free. WordPress publishes its upstream platform code. The reviewed sources did not establish a public release of CDPC's deployed service or a licence for redistributing the original scans. Keep filings, names, identifiers, OCR text and PDFs outside Git. [CDPC](https://cdpc.hn/?page_id=2282) · [WordPress source](https://github.com/WordPress/wordpress-develop)

Three original CDPC PDFs, containing 20, 28 and 29 pages, each yielded the acknowledgment after an independent match to the catalogue. On one decision, Core HTTP and the installed stdio MCP bridge returned the same status. Two Bell imports added one observation in total, which the bridge also retrieved. All calls to CDPC were public reads.
