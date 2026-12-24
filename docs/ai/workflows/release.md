# Release to PyPI

A release publishes the library to every app that installs it. Only Antonio decides when.

How it worked so far: each change bumped `version=` in [`setup.py`](../../../setup.py) in its own
commit and a `vX.Y.Z` tag on that commit published it. From now on the bump is its own pull request.

1. **Pick the number.** Semantic versioning: the patch for fixes, the minor for new methods and
   parameters, and ask Antonio for anything that breaks the public API (the library is still `0.x`).
2. **Open the release pull request** from `main`, titled `chore(release): vX.Y.Z`, that changes only
   `version=` in `setup.py`. Its body lists the pull requests merged since the last tag
   (`git log --oneline vA.B.C..main`).
3. **Antonio merges it.**
4. **Tag the merge commit**, only on Antonio's yes: `git tag vX.Y.Z <sha> && git push origin vX.Y.Z`.
   The tag must match `version=`, or the workflow stops before publishing.
5. **Check the publish run** of [`publish-to-pypi.yml`](../../../.github/workflows/publish-to-pypi.yml)
   and the new version on PyPI (`pip index versions firestore-wrapper`).

The workflow builds with `python setup.py sdist bdist_wheel` and uploads with `twine` and the
`PYPI_API_TOKEN` secret. Before building it stops when the tag is not `v` plus the `version=` of
`setup.py`, or when a test fails; the rest of the gate ran on the pull request.
