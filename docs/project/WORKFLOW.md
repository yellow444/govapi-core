# Workflow

Keep an issue in the repository where the work will land. Core tracks shared design and country guides. Bell tracks free notification imports and the feed format. Track team features in the private repositories.

| Status | Meaning |
|---|---|
| **Backlog** | Planned work whose entry criteria are still open |
| **Ready** | The outcome, acceptance criteria, and dependencies are clear |
| **In progress** | The assignee has started |
| **Review** | The result and supporting evidence are ready for review |
| **Done** | The criteria are met, evidence is recorded, and the issue is closed |

Use milestones for phases and labels for work type and priority. Use the project board's Status field for shared progress. Take at most one implementation issue and one research issue per assignee at a time.

Public issues use official sources, reproducible scenarios, and synthetic data. Keep production credentials, real messages, and private implementation details in their authorized environments.

## When a check needs a person

Record the check in the [human test queue](HUMAN_TEST_QUEUE.md) and link the relevant country guide. Give the tester role, access and environment, exact actions, expected result and what local evidence to retain. Use an existing partner issue when one exists. Keep the issue in **Backlog** with the label `test:human-deferred`. Resume that check when an eligible tester takes it up.

Continue the adapter, automated checks, documentation and release. Record separately which operation actually ran, on what system, and whether the evidence came from provider TEST, a public record or a local fixture. Only an observed result changes that operation's evidence level. [Deferred acceptance card](https://github.com/yellow444/govapi-core/issues/18)

[Roadmap](ROADMAP.md) · [Research](RND.md)
