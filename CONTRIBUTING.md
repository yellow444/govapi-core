# Contributing to GovAPI Core

You can contribute a correction, country guide or adapter through a GitHub pull request. A person, team or authorized coding agent can open a pull request from a fork. Maintainers review the change before merging it. Contributions are submitted under [Apache-2.0](LICENSE). The person or organization submitting the change must have the right to contribute it.

Write guides, interface text and release notes in English. When a portal labels an action in another language, quote the label a user will see and explain what it does in English.

## Pick a first change

- **Correct a guide.** Pick a service in the [operations index](docs/countries/OPERATIONS.md). Link the provider's official instructions and say which caller can submit, read a status or receive a notification. A link to a free client and its source or published license is useful too.
- **Fix an adapter.** Give the country, operation, expected result and actual result. A small synthetic example that reproduces the problem makes a good first PR. For a new country plugin, follow the [plugin contract](PLUGIN_CONTRACT.md).
- **Improve the bot quick start.** Try one read from a fresh installation. An Estonian citizens' initiative can be read without an account using `get_provider_status(country="ee", alias="public-example")`. The [MCP guide](MCP.md) describes how to run Core and connect your client.

To introduce GovAPI to your community, use the [29-second video, English captions and sample posts](docs/project/SHARE_GOVAPI.md).

## Open a pull request

1. Check the [open issues](https://github.com/yellow444/govapi-core/issues) for existing work. Fork the repository, create a branch and make the change there.
2. Run the relevant check and include the command and result. For example, from the repository root, `python -m unittest discover -s tests -p "test_lao_laoreg.py"` exercises a public-register adapter with local fixtures. For an indexed service or a deferred operator check, run `python docs/project/check_human_test_queue.py`.
3. Say what you actually observed. Distinguish a local fixture, a public register, an operator's saved response and a transaction in official TEST. If a person with special access is needed, record their role, environment, steps and expected evidence in the [human test queue](docs/project/HUMAN_TEST_QUEUE.md). Other work can proceed.
4. Open the PR against `main`. Include the official source for provider changes and the test result. Use invented identifiers in public examples. Keep credentials, real case references, original receipts and private code on your machine. This applies to bot-generated logs and screenshots too.

To report a problem without a patch, [open an issue](https://github.com/yellow444/govapi-core/issues/new) with the same short reproduction. For notification imports, use the [Bell contribution guide](https://github.com/yellow444/govapi-bell/blob/main/CONTRIBUTING.md).
