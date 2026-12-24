# Chad · follow a customs declaration in SYDONIA World

A licensed customs broker can use the [DGDDI tracking guide](https://douanes.td/e-douane/suivi-des-declarations-tracking/) to interpret the stage of an existing declaration. The guide describes what to do at each stage. The lookup key, account permissions for reading a specific case and an external API still need confirmation.

## Broker access

The [account procedure](https://douanes.td/e-douane/acces-au-systeme-sydonia-world/) directs the broker to the customs IT directorate in N'Djamena or the competent customs office. The application includes the signed registration form, a certified copy of the valid broker licence, commercial registration, a valid tax ID (NIF) and proof of equipment. Customs IT and the Ministry of Finance must approve access. Training precedes activation.

## What the broker can see or do

| Stage in the [tracking guide](https://douanes.td/e-douane/suivi-des-declarations-tracking/) | Meaning or next action |
| --- | --- |
| Awaiting assignment or under examination | Customs is assigning or reviewing the declaration. |
| Complément demandé | Upload the requested supporting documents through the account. |
| Inspection | Arrange for a representative to attend at the appointed time. |
| Liquidée · Paiement attendu | Review the assessment and pay through E-paiement. |
| Bon à enlever délivré | Print the release slip (BAE) from the account and present it at the depot. |
| Suspended | Contact customs for instructions. |

## Verification before a Bell reader

1. With an authorized broker, open one existing declaration and record the field names used to retrieve it. Check whether the reference stays stable across repeat reads. Keep case details private.
2. Compare the displayed stage with the guide. Check separately for a filing acknowledgement, a release slip and a message addressed to the broker. Record which reference links each item to the declaration.
3. Ask DGDDI about permitted automated access. With a repeatable authorized read, Bell could record when it first sees a stage and later detect changes for the same declaration. A provider event time or delivered notice requires separate evidence.

See the [operations matrix](../OPERATIONS.md) and [operator queue](../../project/HUMAN_TEST_QUEUE.md).
