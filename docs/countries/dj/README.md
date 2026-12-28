# Djibouti

## Port clearance certificate

The [DPCS FAQ](https://www.dpcs.dj/TFBPCS/login/faq.jsp) routes carrier manifests to the port community system and electronic customs declarations to SYDONIA World. A separate [public certificate check](https://www.dpcs.dj/TFBPCS/login/checkepc.jsp?language=fr) asks for an EMS reference and a CAPTCHA. The [shipment directory](https://www.dpcs.dj/TFBPCS/login/track-shipments.jsp?language=fr) describes it as a port clearance certificate check.

An operator holding an existing certificate can compare the returned information with the original. Ask DPCS which authority issues it, how the EMS reference relates to the shipment and whether the carrier can retrieve a manifest decision separately. The public form was inspected without submitting a reference. Bell needs an approved machine interface for repeat checks. The form establishes neither a manifest receipt nor notification delivery.

## Public procurement status and awards

Anyone can open the CNMP [award register](https://marchespublics.gouv.dj/attribution) and follow a procurement link without signing in. For a Core lookup, preserve the reference as text, including leading zeroes. Check it against the detail page and read the procurement status there. The register may list a single page several times, once for each lot.

### Local lookup

Load `plugins/dj.json` with `--status-config` pointing to a JSON file outside the checkout. For example, use `{"dj":{"purchase":"01928"}}` and call `get_provider_status(country="dj", alias="purchase")`. Core searches up to three register pages and checks the matching card against the published awards. The result includes the procurement status, source URL and ordered lots. A single award without a published lot number has `lot: null`.

Two checks through Core and Bell on 28 December 2026 confirmed all five awards. All three pages showed **Attribué** (awarded) at procurement level. Each award was dated 30 September 2026.

| Procurement | Lot | Supplier | Validated amount |
| --- | --- | --- | --- |
| [01930](https://marchespublics.gouv.dj/marche/cnmp-6zhhc) | No lot shown | PBIS SARL | 40,168,000 DJF |
| [01929](https://marchespublics.gouv.dj/marche/cnmp-6zo1d) | No lot shown | STCD | 14,646,193 DJF |
| [01928](https://marchespublics.gouv.dj/marche/cnmp-6z59q) | 1 | MARILL | 11,283,000 DJF |
| 01928 | 2 | STCD | 6,550,000 DJF |
| 01928 | 3 | STCD | 4,143,771 DJF |

### Bell change tracking

Store the detail URL and reference together. Compare the procurement status once per page. Within that page, match awards by the explicit lot number, or use one unnumbered record when the page shows a single award without a lot. For 01928, the register lists lots in the order 3, 1, 2 and the detail page lists 1, 2, 3. Supplier names also repeat across lots.

Run Bell with a separate archive for each alias.

```sh
python bell.py --public-case dj --reference purchase --organization office --environment prod --db /private/purchase.sqlite --output /private/purchase.json
```

The first complete read establishes a baseline. Each change creates a new observation with the reference, status, all lots and observation time. Use `list_notifications(country="dj", reference="purchase")` after loading the feed into Core. A missing or duplicate lot, a changed card link or a failed read leaves the previous snapshot intact. If the award moves beyond the first three register pages, the lookup requires review.

The two reads showed no change. The public pages establish the published results. Private delivery and a live transition remain unverified.
