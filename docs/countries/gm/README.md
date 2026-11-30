# The Gambia · Check a clearing agent before handing over a declaration

An importer can look up a clearing agent in the Gambia Revenue Authority's public ASYCUDAWorld directory. GovAPI confirms that the agent's complete code and name appear together. The table publishes contact details but supplies no licence issue or expiry date. For an existing shipment, follow the declaration and release procedure in the [customs guide](CUSTOMS.md). [GRA public services](https://asycuda.gra.gm/asyworld/public/services)

## Check one company in Core

1. Open **Services → Find Clearing Agents**. Look for the company you intend to use and compare its full **Code** and **Name** to those supplied by the agent. Preserve the ten digits, including any leading zero. The public directory opened without a sign-in or fee. [GRA directory](https://asycuda.gra.gm/asyworld/public/services)
2. Save the two values together in a JSON file outside Git. Replace the placeholders below. Choose a neutral local alias that you can reuse in Bell and MCP.

   ```json
   {"gm":{"my-agent":"<ten-digit code>|<full published name>"}}
   ```

3. Install `beautifulsoup4` in Core's Python environment. Start Core with the local configuration, select **The Gambia**, choose **my-agent** and click **Check status**.

   ```sh
   python serve.py --plugin plugins/gm.json --status-config /private/cases.json --port 8765
   ```

   Core makes the same fixed page-selection request as the public button. The check runs locally against the returned table. If the code is missing, duplicated, or associated with a different name, Core returns an unconfirmed lookup. The read-only MCP tool accepts `get_provider_status(country="gm", alias="my-agent")`. It returns the listing status, its public source and how it was retrieved. The name, code and contact details stay out of the result.

## Record the first observation in Bell

From the Bell checkout, run the following command twice for one organization. The first run adds one event. Later successful checks keep its original UTC observation time.

```sh
python bell.py --public-case gm --environment prod --reference my-agent --organization my-office --core-port 8765 --db /private/agent.sqlite --output /private/agent-feed.json
```

Restart Core with the same options and add `--bell-feed /private/agent-feed.json`. Open **Notifications** or call `list_notifications(country="gm", reference="my-agent")` from your local MCP client. Use a separate alias, database and feed for a different agent. A listing records what GRA displayed when you checked it. For licence validity or a decision on a specific import, request the authority's original dated record.

## Evidence and access

Two different company entries were matched in the official public directory. Core displayed each result, Bell kept one event per archive after repeat polling, and an independently installed MCP read the status and the archive after a restart. Reassigning an archived alias to the other company was rejected. The public lookup is separately available to anyone using the official site. The deployed GRA module's source licence and third-party access to a declaration or its delivery notices remain unverified. [GRA public services](https://asycuda.gra.gm/asyworld/public/services)
