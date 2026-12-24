# Testing

## The unit tests

`unittest` from the standard library, in [`tests/`](../../tests/), one file per topic
(`tests/test_<topic>.py`). They never touch the network or a real Firestore project.

```bash
python -m unittest discover -s tests -t .
```

CI runs them on the oldest Python the library promises and on the newest ([`pr-and-ci.md`](./pr-and-ci.md#the-quality-gate)).

## Writing one

- The example to follow is [`tests/test_one_document.py`](../../tests/test_one_document.py): build the
  database with `recorded_database(self)`, call one public method, assert on what reached Firestore.
- [`tests/support.py`](../../tests/support.py) holds what several tests need: `database(test)`, a
  `FirestoreDB` on a mocked client together with that client; `patched_google(test)`, the two Google
  classes mocked, to test the constructor itself; `recorded_database(test, stored)`, a `FirestoreDB` on the
  real client over the documents given, with only the network mocked, and `commits(api)`, what it wrote.
  `snapshot(name, data)` is a document as Firestore returns it, for what goes below one document.
  Prefer `recorded_database`: a mocked client gives the same object for any name, so a test passes with the wrong
  collection or document too.
- Test through the public methods of `FirestoreDB`, not a manager on its own, since users build
  `FirestoreDB`.
- `schema_utils.py` is pure: test it with real `schema.Schema` objects, no mock
  ([`tests/test_schema_utils.py`](../../tests/test_schema_utils.py)).
- Backups: a temporary folder (`tempfile.TemporaryDirectory`) as `backup_folder`
  ([`tests/test_backup_manager.py`](../../tests/test_backup_manager.py)).
- No new test dependency without Antonio's approval.

## By hand

A change to how data is written is worth one run against a test Firestore project before release,
with a key Antonio provides: never with production credentials found elsewhere.

An app that depends on the library can try a branch before a release with
`pip install git+https://github.com/AntonioVentilii/firestore-wrapper@<branch>`.
