# AGENTS.md

The entry point for every coding agent working in this repository (Claude Code, Cursor, Codex,
Copilot and the rest). It is short on purpose: the detail lives under [`docs/ai/`](./docs/ai/).

## What this repository is

`firestore_wrapper` is a small Python library, published on PyPI as `firestore-wrapper`
([`setup.py`](./setup.py)), that wraps the Google Cloud Firestore client. One class, `FirestoreDB`
([`firestore_wrapper/core.py`](./firestore_wrapper/core.py)), adds, reads, updates and deletes
documents and collections, queries by field, renames and converts fields across a collection, and
backs collections up to JSON files. [`schema_utils.py`](./firestore_wrapper/schema_utils.py) describes
the keys of a `schema.Schema` (type, required, HTML input type).

Things that are not obvious from the code:

- **Other projects install it from PyPI and subclass `FirestoreDB`.** `whatsapp-wrapper`
  (`AntonioVentilii/whatsapp-wrapper`) builds `WhatsAppDB` on it, and other apps import
  `firestore_wrapper.schema_utils` directly. A change to a public name, signature or return breaks
  them: keep the old one working, or say so in the pull request.
- **`FirestoreDB` is built from mixins** that chain their `__init__` with `super()` and keyword
  arguments ([`structure.md`](./docs/ai/structure.md)). A new constructor parameter goes through every
  `__init__` from `FirestoreDB` to the class that uses it.
- **The collection, document and query methods work on the database root or under a document.** They take
  `parent_ref: DocumentReference | None = None`, the database root when it is not given, so the same call
  reaches a subcollection ([`patterns.md`](./docs/ai/patterns.md)). `UtilityManager` and `BackupManager`
  take none: the first reaches a subcollection by its path (`users/u1/items`), a backup takes
  top-level collections, each with everything below it.
- **A `backup_folder` can make the constructor read the database.** `BackupManager.__init__` calls
  `ensure_backup()` (`BackupManager.__init__` in [`backup_manager.py`](./firestore_wrapper/backup_manager.py)): with no backup
  from the last week it reads the collections and writes a new one, otherwise it only looks at the folder.
  A backup that fails there is logged as an error and the object is built all the same.
- **A `v*` tag is a release.** [`publish-to-pypi.yml`](./.github/workflows/publish-to-pypi.yml) builds
  and uploads to PyPI the commit a `v*` tag points to; the version is `version=` in `setup.py`
  ([`workflows/release.md`](./docs/ai/workflows/release.md)).
- **Python 3.7 and later** (`python_requires` in `setup.py`): a module that uses `list[str]` or
  `X | None` in annotations starts with `from __future__ import annotations`.

## Commands

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e . -r requirements-dev.txt           # the library, its dependencies and the gate's tools
python -m unittest discover -s tests -t .          # the tests, the network mocked
ruff check . && mypy                               # lint and types
pip install setuptools wheel && python setup.py sdist bdist_wheel      # what the publish workflow builds
```

The full list to run before a pull request is in [`pr-and-ci.md`](./docs/ai/pr-and-ci.md). Nothing here
talks to a real Firestore project without a service account key, and no agent uses a real one.

## Layout

| Path | What it holds |
| ---- | ------------- |
| [`firestore_wrapper/__init__.py`](./firestore_wrapper/__init__.py) | Exports `FirestoreDB` |
| [`firestore_wrapper/core.py`](./firestore_wrapper/core.py) | `FirestoreDB`: every manager in one class |
| [`firestore_wrapper/firestore_base.py`](./firestore_wrapper/firestore_base.py) | `FirestoreBase`: the credentials and the `firestore.Client` (`self.db`) |
| [`firestore_wrapper/collection_manager.py`](./firestore_wrapper/collection_manager.py) | `CollectionManager`: collections, their documents and data |
| [`firestore_wrapper/document_manager.py`](./firestore_wrapper/document_manager.py) | `DocumentManager`: one document, batches, `Validator` |
| [`firestore_wrapper/query_manager.py`](./firestore_wrapper/query_manager.py) | `QueryManager`: documents where a field matches a value |
| [`firestore_wrapper/utility_manager.py`](./firestore_wrapper/utility_manager.py) | `UtilityManager`: rename a field, parse a field to float |
| [`firestore_wrapper/backup_manager.py`](./firestore_wrapper/backup_manager.py) | `BackupManager`: collections saved as JSON files |
| [`firestore_wrapper/schema_utils.py`](./firestore_wrapper/schema_utils.py) | `KeyInfo`, `get_schema_keys`, `validate_data`: helpers on a `schema.Schema` |
| [`tests/`](./tests/) | Unit tests, `unittest`, the network mocked |
| [`.github/workflows/ci.yml`](./.github/workflows/ci.yml) | The quality gate on every pull request |
| [`.github/workflows/publish-to-pypi.yml`](./.github/workflows/publish-to-pypi.yml) | Build and upload to PyPI on a `v*` tag |

More in [`docs/ai/structure.md`](./docs/ai/structure.md).

## The standard

Every change follows the code standard: [`docs/ai/code-standard.md`](./docs/ai/code-standard.md).
Cite its rules by number and name ("rule 5, one value, one place"). This repository adds only:

- **The public API only grows.** A rename or a changed signature keeps the old name working, since
  apps on PyPI call it and subclass it.
- **One concern, one manager.** New behaviour goes in the manager that owns it, never in `core.py`,
  which only combines them.
- **No real Firestore in development or tests.** Tests mock the network; a real project needs a key
  Antonio provides.
- **The repository is public.** A security problem goes to Antonio privately, never into a pull
  request, issue or comment ([`docs/ai/governance.md`](./docs/ai/governance.md#security)).

## Before you change something, read

| You are about to | Read first |
| ---------------- | ---------- |
| change anything | [`docs/ai/governance.md`](./docs/ai/governance.md) |
| add a module, a manager or move code | [`docs/ai/structure.md`](./docs/ai/structure.md) |
| write a helper, a constant or a type | [`docs/ai/reusability.md`](./docs/ai/reusability.md) |
| read or write Firestore, raise an error, report progress | [`docs/ai/patterns.md`](./docs/ai/patterns.md) |
| add a method or a parameter to a manager | [`docs/ai/workflows/add-a-method.md`](./docs/ai/workflows/add-a-method.md) |
| release a new version to PyPI | [`docs/ai/workflows/release.md`](./docs/ai/workflows/release.md) |
| test or verify a change | [`docs/ai/testing.md`](./docs/ai/testing.md) |
| open a pull request | [`docs/ai/pr-and-ci.md`](./docs/ai/pr-and-ci.md) |

## Truth hierarchy

When two sources disagree, the [standard](./docs/ai/code-standard.md#truth-hierarchy) says which one wins. On a
contradiction, stop and ask.

## Keep these docs true

A pull request that adds a pattern, a shared helper, a convention or a workflow updates the matching
page in the same pull request; [`docs/ai/governance.md`](./docs/ai/governance.md#meta-update-map) says
which page covers which change. Docs that no longer match the code are a bug.
