# Seychelles · Read a securities dealer’s licence surrender

A securities dealer, client or compliance officer can check an FSA public notice for a particular company’s licence surrender. The notice gives the effective date. Its publication has a separate date. On one reviewed notice, the surrender took effect two days before publication. The same date appeared in both fields on another. [FSA regulatory updates](https://fsaseychelles.sc/media-corner/regulatory-updates)

## Check one notice

1. In **Regulatory Updates**, open a notice titled **Surrendering of Securities Dealer Licence of …**. Copy the company’s exact legal name and `SD` number from the headline. For this reader the article must expressly record surrender under section 30(1) and state the effective date. Some articles also discuss a representative’s `SDR` licence. Core checks that the headline and operative paragraph refer to the same parties, and reports only the company’s dealer licence event. [FSA publication catalogue](https://fsaseychelles.sc/media-corner/regulatory-updates)
2. Create a private UTF-8 JSON file outside Git. Map a local alias to `notice-slug|dealer licence number|exact legal name`. The slug is the portion of the original URL after `/media-corner/regulatory-updates/`. The invented example below shows the format.

   ```json
   {"sc":{"my-dealer":"surrendering-of-securities-dealer-licence-of-fictional-example|SD999|Fictional Securities Ltd"}}
   ```

3. Install `beautifulsoup4` in the Python environment running Core. From its checkout, run the command below. Select **Seychelles**, choose your alias and click **Check status**. Core requests the selected public article on the FSA host, then matches the dealer and number locally. It reuses the same downloaded article for up to 45 seconds during repeated local reads. It returns `surrender_effective_on` from the operative sentence and `notice_published_on` from the dated article. A read-only MCP client can call `get_provider_status(country="sc", alias="my-dealer")`.

   ```console
   python serve.py --plugin plugins/sc.json --status-config "<private cases.json>"
   ```

4. To use a retained original, download the original HTML from the same FSA article. Save it in a private directory outside Git as `<sha256>.html`, where the filename is the lowercase SHA-256 of the unchanged bytes. Set `GOVAPI_SC_NOTICE_DIR` to that directory and append `|<sha256>` to the selector. Core checks the digest, article’s canonical URL, dealer, licence number and operative text. The result reports `retrieval=operator-saved`. Preserve the source URL and retrieval date locally. The official capital-markets directory separately lists regulated entities. An absent name does not establish a surrender. [FSA regulated entities](https://fsaseychelles.sc/regulated-entities/capital-markets)

## Follow the event in Bell

Append `|YYYY-MM-DD|YYYY-MM-DD` to the three-field selector using the effective date first and publication date second. If you use a saved original, its final digest follows these dates. Restart Core with this mapping and run Bell for the organization. A repeated import retains the first local UTC observation.

```console
python bell.py --public-case sc --reference my-dealer --organization local-office --environment prod --db "<private office.sqlite>" --output "<private feed.json>"
```

Restart Core with the same map and `--bell-feed "<private feed.json>"`. Read `list_notifications(country="sc", reference="my-dealer")` through MCP. The archive shows the two FSA dates and Bell’s own `observed_at`. The licence number, company name, representative and article path stay out of the archive and MCP results. Private delivery, subsequent decisions and present-day licence status require their own records.

## Surrender procedure and free access

The FSA says a licensee can surrender its licence by giving prior written notice to the Authority. The notice should give the reasons, intended effective date, arrangements for discharging liabilities and transfer of client business. Its enforcement page also explains revocation and suspension, which require their own operative decisions. A third-party filing or private notification API and a TEST environment for this process have not been established. [FSA regulatory enforcement procedures](https://fsaseychelles.sc/enforcement/regulatory-enforcements)

Anyone can open the public notices without an account or payment. GovAPI’s code is Apache-2.0. The reviewed pages did not identify an independently published client for this exact notice type, a source-code licence for the FSA website or terms granting reuse of the full notice corpus. [Free FSA notice catalogue](https://fsaseychelles.sc/media-corner/regulatory-updates)

**Deferred operator check.** An authorized compliance or legal officer of the dealer can compare its own written surrender, licence number, requested date and FSA correspondence with the published effective and publication dates. Check any acknowledgement or service timestamp against the firm’s own copy. Keep that correspondence, representative details and the case mapping local.
