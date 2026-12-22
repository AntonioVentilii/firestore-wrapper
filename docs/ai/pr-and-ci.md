# Pull requests and CI

One purpose per pull request, whatever its size, and pull requests that start in parallel from
`main` rather than stacked: rules 2 (scoped) and 3 (parallel, not stacked) of the
[standard](./code-standard.md).

## Title

Conventional Commits, as the history already writes them: `type(scope): imperative sentence`, with
the module as the optional scope.

- `fix(utility): ...`
- `refactor(schema): ...`
- `docs(ai): ...`

A title that needs "and" between two things is two pull requests.

## Body

Plain prose or short bullets: why (what was broken or missing, with the evidence), what changes, how
it was checked, and what a user of the library has to change, if anything. No AI attribution lines;
no line starts with `Test:` or `Fix:`.

## CI

One workflow today, [`publish-to-pypi.yml`](../../.github/workflows/publish-to-pypi.yml): on a `v*` tag
it builds the package with Python 3.11 and uploads it to PyPI. Nothing runs on a pull request yet;
the quality gate (lint, types, tests, size limits) comes in its own pull request and gets its section
here.

## Before opening a pull request

1. `pip install -e .` and `python -c "import firestore_wrapper, firestore_wrapper.schema_utils"`.
2. The tests, once there are any ([`testing.md`](./testing.md)).
3. `python setup.py sdist bdist_wheel` when `setup.py` changed.
4. The docs pages the change makes stale ([`governance.md`](./governance.md#meta-update-map)).

## Merging

Antonio merges every pull request by hand: never merge, never turn on auto-merge. `main` requires a
pull request. A merge does not publish: only a `v*` tag does
([`workflows/release.md`](./workflows/release.md)).
