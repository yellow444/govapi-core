# Türkiye · Find the Competition Board's decision on a notified merger

An enterprise following its own acquisition, its authorized adviser or a public reader can consult the Competition Authority's English and Turkish materials. The Turkish Board register publishes reasoned decisions. A requesting party can separately file through the authenticated e-Devlet application portal using the applicable merger notification form. [Competition Authority on e-Devlet](https://www.turkiye.gov.tr/rekabet-kurumu) · [Application portal](https://www.turkiye.gov.tr/rekabet-kurumu-basvuru-portali) · [2026 changes to the merger rules and form](https://www.rekabet.gov.tr/en/Guncel/mergers-and-acquisitions-legislation-updated-758a39dc1e07f11193f50050568585c9)

1. Open **Kurul Kararı Arama**. Look for **Birleşme ve Devralma** (merger and acquisition). Check **Karar Sayısı** (Board decision number), **Karar Tarihi** (decision date) and the transaction. **Yayımlanma Tarihi** is the website publication date. A search by a decision number returned additional records in this check. Select only an exactly matching row. [Board decisions](https://www.rekabet.gov.tr/tr/Kararlar)
2. Open **Kararla ilgili davaları göster** next to that entry. Its **Kurul Kararı** panel repeats the selected decision number, category, date and transaction. Open the transaction link in this panel to obtain the Authority's decision PDF. Any court proceedings listed elsewhere on the page are separate records.
3. Match the PDF's first-page **Dosya Sayısı** (case file number), **Karar Sayısı**, **Karar Tarihi** and **DOSYA KONUSU** (subject of the case). The subject often describes a request for permission. Read **SONUÇ** (conclusion) for the Board's actual disposition. A statement that the Board grants permission to the transaction and records its vote establishes a decision. An announcement of a proposed acquisition or the act of filing establishes a different milestone.
4. An enterprise or its authorized adviser can additionally compare those fields with its own filing acknowledgement and subsequent formal notice. Record the delivery time from its private notice. The public register provides no evidence of when that party received service. Keep the case file, party names, links to individual records and receipts locally. Use the current form and rules for any filing. [Authority's filing guidance and amendments](https://www.rekabet.gov.tr/tr/Guncel/birlesme-ve-devralma-mevzuati-guncellendi-f454d2c51e07f11193f50050568585c9)

## Connect one organization's case to Core and Bell

1. Copy the complete file number, Board decision number and the `kararId` value from the selected official detail link. In a JSON file outside Git, assign them a local alias. The two sides of the vertical bars must contain the values as printed, without extra spaces.

   ```json
   {"tr":{"my-merger":"<file number>|<decision number>|<lowercase record UUID>"}}
   ```

2. Install `pypdf==6.13.1` in Core's Python environment. Start Core from its checkout and open the local address it displays. Select **Türkiye → my-merger → Check status**. Core reads the Board decision panel and its linked PDF from the Authority, compares the complete transaction subject, the identifiers and the date, then checks the operative grant and vote.

   ```sh
   python serve.py --plugin plugins/tr.json --status-config "/absolute/private/status.json"
   ```

3. From Bell's checkout, run the command below twice. Use one organization and its own local database. Bell records the time of the first successful observation and retains it on subsequent reads. The archive binds the alias to the decision, its date and the matched transaction.

   ```sh
   python bell.py --public-case tr --reference my-merger --organization local-team --environment prod --db "/absolute/private/bell.sqlite" --output "/absolute/private/feed.json"
   ```

4. Restart Core with the original arguments plus `--bell-feed "/absolute/private/feed.json"`. Open **Türkiye → Notifications**, or use the installed read-only MCP tools `get_provider_status(country="tr", alias="my-merger")` and `list_notifications(country="tr", reference="my-merger")`. The status reports the calendar decision date. The feed's `observed_at` records a local read. The Authority's authenticated delivery notice is a separate document.

The public reader supports text-readable originals containing a matching first-page subject and an express unanimous authorization in the supported final wording. Scans, conditional approvals, refusals and unfamiliar formats require an operator to read the decision. Only the government register and selected original are queried. Apache-2.0 covers GovAPI code. [GovAPI licence](../../../LICENSE)

**Evidence from 30 November 2026.** Anonymous HTTPS reads returned the public search page, two distinct decision detail pages, and two text-readable PDF originals. The entire transaction subject, exact decision number and Board date agreed across the public card and each original. Both originals had a case file number and an explicit grant of permission in the conclusion. The Board dates were **17 September 2026** and **20 August 2026**. Both search entries showed **30 November 2026** as their website publication date. Repeat downloads had identical SHA-256 digests. Chromium loaded both official decision pages. For each case, Core read the date and disposition, and Bell added one observation on the first poll and zero on the second. After restarting Core, its browser interface and the installed read-only MCP wheel returned the two decision dates and their respective first observations. This check concerned published decisions. An applicant submission, private status API and agency delivery remain unverified.

**Access, price and existing implementations.** The official register and downloads were free to read without an account. A separate third-party search lists free access to Competition Board decisions. An independent Hugging Face dataset publishes downloadable data and methodology. Its public root contained documentation and data but no scraper implementation at the time of inspection. A commercial Apify actor also offers structured decisions and alerts. Public source code for that actor or the deployed official register was not established. The Authority's website carries a rights-reserved footer. A licence for redistributing the original PDF collection was not established here. [Free decision search](https://karar.kurulmazbarishan.com/rekabet-kurulu-kararlari) · [Public dataset and reuse notes](https://huggingface.co/datasets/emirms/turkish-competition-authority-decisions) · [Apify actor and pricing](https://apify.com/coolwind/turkish-competition-authority-decisions) · [Official register](https://www.rekabet.gov.tr/tr/Kararlar)
