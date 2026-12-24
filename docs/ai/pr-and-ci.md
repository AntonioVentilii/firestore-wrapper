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

- [`ci.yml`](../../.github/workflows/ci.yml), on every pull request and on pushes to `main`: the quality
  gate below. Its token can only read the repository.
- [`publish-to-pypi.yml`](../../.github/workflows/publish-to-pypi.yml): on a `v*` tag it checks that
  the tag is the version of `setup.py`, runs the tests, builds the package and uploads it to PyPI.

## The quality gate

Set at the code of the day it came in; it only gets stricter. `main` requires one check, `checks-pass`,
which fails unless every other job succeeded: a new job goes in its `needs`.

| Job | What it checks | Where the limits are |
| --- | -------------- | -------------------- |
| `lint` | pyflakes and pycodestyle, the size and nesting of functions, boolean flags, commented-out code, straight code, likely bugs, bare numbers, names, sorted imports, current syntax, quotes; the dash rule | [`ruff.toml`](../../ruff.toml), [`check-dashes.sh`](../../.github/scripts/check-dashes.sh) |
| `types` | mypy on the package, every function annotated | [`mypy.ini`](../../mypy.ini) |
| `size` | the length of each Python file, duplicated code | [`check-file-length.sh`](../../.github/scripts/check-file-length.sh), [`check-duplication.sh`](../../.github/scripts/check-duplication.sh), [`.jscpd.json`](../../.jscpd.json) |
| `unit-tests` | the tests, on the oldest Python the library promises and the newest | [`ci.yml`](../../.github/workflows/ci.yml) |
| `unit-tests-oldest-firestore` | the tests, on the oldest `google-cloud-firestore` the library accepts | [`setup.py`](../../setup.py) |

A `# noqa: ...` or a `# type: ignore[...]` on a line is that line's baseline: the code that was over
a limit when the gate came in. The boolean flags and the long signatures of the public API keep
theirs, since apps call them; every other one goes in the pull request that fixes its line, and the
gate fails on one no longer needed. A pull request that lowers the duplication lowers the threshold
with it. Never add a baseline, raise a limit or loosen a threshold to get to green (rule 11 of the
standard): change the code.

## Before opening a pull request

1. `pip install -e . -r requirements-dev.txt`
2. `python -m unittest discover -s tests -t .`
3. `ruff check .` and `mypy`
4. `bash .github/scripts/check-dashes.sh` and `bash .github/scripts/check-file-length.sh`
5. `bash .github/scripts/check-duplication.sh` (needs Node)
6. `pip install setuptools wheel && python setup.py sdist bdist_wheel` when `setup.py` changed.
7. The docs pages the change makes stale ([`governance.md`](./governance.md#meta-update-map)).

## Merging

Antonio merges every pull request by hand: never merge, never turn on auto-merge. `main` takes only
pull requests, squashed, with `checks-pass` green and every review thread resolved, and only
collaborators can open one. A merge does not publish: only a `v*` tag does
([`workflows/release.md`](./workflows/release.md)).
