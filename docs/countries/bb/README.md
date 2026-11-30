# Barbados · Follow a formal planning application

The Planning and Development Department publishes the current status of formal planning applications in its Digital Registers. Applicants, agents and members of the public can use the free register search without an account. The ePortal separately supports filing and monitoring applications owned or controlled by its registered user. [Digital Search](https://registers.townplanning.gov.bb/digital) · [Department’s ePortal guide](https://planning.gov.bb/news/about-eportal)

## Read your application

1. Open **Digital Search** and find the record using its application reference. Check that its file type is **Formal Application**. Copy the full reference with its slashes and final letter. Complaints, tree permissions and other application types have their own register entries. [Public registers](https://registers.townplanning.gov.bb/)
2. Create a UTF-8 JSON file outside both checkouts. Replace the placeholder with the reference for that application.

   ```json
   {"bb":{"my-planning":"<formal application reference>"}}
   ```

3. From Core run `python serve.py --plugin plugins/bb.json --status-config "<absolute mapping path>"`. Open the printed local address, select **Barbados**, choose **my-planning** and click **Check status**. A connected MCP client can call `get_provider_status(country="bb", alias="my-planning")`.
4. **Submitted** and **Permitted** reproduce the register's current status. The field `received_at` preserves the UTC timestamp from `dateReceived`, when the register says the department received the application. The lookup provides no date for the grant of permission. For conditions attached to a permit, consult the actual decision.

Core uses the same public GET search as the department's website. The route on `registers.townplanning.gov.bb` is `/api/v1/register/search` with the exact reference in `q` and an empty `b`. This is a website interface whose response format may change. Core requires a single result, the matching reference, the formal application file type, a supported state and a valid receipt timestamp. Names, location, description, coordinates and identifiers stay out of the status response.

## Follow it in Bell

Keep Core running. From the Bell checkout run the following with Core's port and a private local directory for this organization's database and export.

```sh
python bell.py --public-case bb --reference my-planning --organization local-office --environment prod --core-port 8765 --db "<local-directory>/planning.db" --output "<local-directory>/planning-feed.json"
```

Restart Core with the original arguments plus `--bell-feed "<local-directory>/planning-feed.json"`. Open **Notifications** or call `list_notifications(country="bb", reference="my-planning")`. Bell records the first time the organization observes each supported status of that application. An unchanged status retains one entry. A new watch on an already permitted application starts at **Permitted**. The register's receipt time and Bell's local observation time are separate.

## Filing, alternatives and verification

Applicants, individual planning agents and planning companies can register for ePortal, activate by email, fill in the form and upload the required material. The department also offers payments through EZ Pay and monitoring for applications the user made or controls. The reviewed material establishes the official web workflow. A public filing API, TEST filing service and applicant notification API remain unconfirmed. [ePortal services and application process](https://planning.gov.bb/news/about-eportal)

The department's website already provides free public searches. Section 66 of the Planning and Development Act addresses access to the register and prescribed fees for inspection or copying. A public repository for the deployed register and a general licence for redistributing its records were not established. [Official digital register](https://registers.townplanning.gov.bb/) · [Planning and Development Act](https://oag.gov.bb/attachments/Planning%20and%20Development%20Act%2C%202019-5.pdf)

Two public formal applications returned **Submitted** and **Permitted** respectively. Core's browser interface, its HTTP endpoint and an independently installed stdio MCP bridge agreed on each status and receipt timestamp. Two Bell imports per application produced one observation for each. A future applicant or authorized agent with an existing decision can compare the public record with their ePortal status, permit conditions and any actual service notice. Keep the case reference and supporting documents locally. That personal check is deferred.
