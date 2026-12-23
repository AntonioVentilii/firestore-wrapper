# Governance

## Truth hierarchy

Highest wins:

1. The code on `main`.
2. CI: the workflows under [`.github/workflows/`](../../.github/workflows/).
3. `CODEOWNERS` (none yet: Antonio reviews everything).
4. These pages.
5. [`AGENTS.md`](../../AGENTS.md) and the code standard.
6. Tool layers: [`CLAUDE.md`](../../CLAUDE.md) and any other.

A contradiction is a bug in the lower source: stop and ask, or fix the lower one in its own change.

## Protected paths

Read freely; change only when the task asks for it.

| Path | Why |
| ---- | --- |
| `version=` in `setup.py` | The release number: it changes only in a release ([`workflows/release.md`](./workflows/release.md)). |
| `install_requires` in `setup.py` | The runtime dependencies. A new one needs Antonio's approval: every app that installs the library gets it. |
| `python_requires` and the classifiers in `setup.py` | Which Pythons the library promises to run on. |
| `.github/workflows/publish-to-pypi.yml` | It publishes to PyPI with the `PYPI_API_TOKEN` secret. |
| `.github/workflows/ci.yml`, `.github/scripts/`, `ruff.toml`, `mypy.ini`, `.jscpd.json`, `requirements-dev.txt` | The quality gate: its limits only get stricter ([`pr-and-ci.md`](./pr-and-ci.md#the-quality-gate)). |
| `LICENSE` | MIT; never change it. |

## What an agent may do without asking

- Change the modules under `firestore_wrapper/` within the scope of the task, with the tests and the
  docs that go with it.
- Build the package locally and run the checks in [`pr-and-ci.md`](./pr-and-ci.md).

## What an agent must ask about first

- Merging anything: Antonio merges every pull request by hand.
- Pushing a tag or publishing to PyPI: a `v*` tag is a release.
- A change that breaks the public API (a removed or renamed name, a changed signature or return).
- A new dependency, a new module or package.
- Deleting a file, a function, a dependency or a configuration.
- Any call to a real Firestore project: it needs a real key and acts on real data.

## Security

The repository is public. A security problem (a secret, a way to read or write what one should not)
is never described in a pull request, an issue or a comment: tell Antonio privately. He decides how
it lands (a private advisory, a private fork).

## Meta-update map

Update the page in the same pull request as the change that makes it stale.

| When the change | Update |
| --------------- | ------ |
| adds, moves or splits a module or a manager | `structure.md`, the layout in `AGENTS.md` |
| adds a public class, method, helper, constant or type | `reusability.md` |
| changes how data is read or written, an error raised or progress reported | `patterns.md` |
| removes an anti-pattern | its line in `patterns.md` |
| adds tests or a test command | `testing.md` |
| changes CI, a local gate or the PR conventions | `pr-and-ci.md` |
| changes the steps of a recurring kind of change | the page under `workflows/` |
| changes what users of the library see | the root `README.md` |
| adds a rule every agent must know before any change | `AGENTS.md` |
