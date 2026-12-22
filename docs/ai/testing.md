# Testing

## Today

There are no tests yet. Until there are, verify a change by importing the package and by reading
the calls it makes:

```bash
pip install -e .
python -c "import firestore_wrapper, firestore_wrapper.schema_utils"
```

## Writing the first ones

- `unittest` from the standard library, in a `tests/` folder at the root, one file per topic
  (`tests/test_<topic>.py`), run with `python -m unittest discover -s tests -t .`. No new test
  dependency without Antonio's approval.
- Never a real Firestore project. Build a `FirestoreDB` with
  `google.oauth2.service_account.Credentials.from_service_account_file` and
  `google.cloud.firestore.Client` patched where `firestore_base.py` imports them, then assert on the
  calls the method makes on the mocked client (`collection`, `document`, `set`, `update`, `batch`).
- `schema_utils.py` is pure: test it with real `schema.Schema` objects, no mock.
- Backups: a temporary folder (`tempfile.TemporaryDirectory`) as `backup_folder`.
- Test through the public methods of `FirestoreDB`, not a manager on its own, since users build
  `FirestoreDB`.

When the first tests land, this page names the example to follow and CI runs them
([`pr-and-ci.md`](./pr-and-ci.md)).

## By hand

A change to how data is written is worth one run against a test Firestore project before release,
with a key Antonio provides: never with production credentials found elsewhere.

An app that depends on the library can try a branch before a release with
`pip install git+https://github.com/AntonioVentilii/firestore-wrapper@<branch>`.
