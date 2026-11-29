# Ireland · Read a published planning appeal decision

An Coimisiún Pleanála publishes individual planning appeal records. Core reads the summary table on the official HTML page for a case chosen by the operator. Anyone with the public case number can use this route. [Commission case search](https://www.pleanala.ie/) · [Commission FAQ](https://www.pleanala.ie/en-ie/faqs/how-can-i-find-out-if-someone-has-appealed-a-plann)

1. Take the numeric case number from the Commission's search or your existing correspondence. Save a UTF-8 file outside the checkout with an entry such as `{"ie":{"my-appeal":"<numeric case number>"}}`.
2. From the Core checkout run `python serve.py --plugin plugins/ie.json --status-config "<mapping.json>"`. Select **Ireland → my-appeal → Check status**. A bot connected to Core can call `get_provider_status(country="ie", alias="my-appeal")`.
3. Read the summary and its `decision_date` in YYYY-MM-DD format. Recognized decisions include granting permission with conditions, granting permission and refusing permission. For other signed decisions, Core reports **Decision recorded**. The calendar date is the date of signature. A pending appeal or a changed page layout can have no readable signed decision.

The reader fetches one page from the Commission. It matches the full numeric reference, checks that the record is a planning appeal and reads the labelled decision and date fields. Names, document contents, addresses and source identifiers stay out of the response. A live published appeal returned **Grant permission with conditions**. The Commission provides a separate online filing service and sets reuse terms for its public sector information. [Online appeals platform](https://www.pleanala.ie/en-ie/making-a-planning-appeal/onlineappealsplatform) · [Reuse terms](https://www.pleanala.ie/en-IE/Re-Use-of-Public-Sector-Information-%28PSI%29)

The Ireland notifications pane can also display a Revenue customs acknowledgement when an organization connects its own Bell archive. [Customs receipt setup](README.md)
