# Patterns

## The ones to follow

- **Start from `parent_ref or self.db`.** A collection, document or query method takes
  `parent_ref: DocumentReference = None`, last in the signature (in `get_document_data` it comes
  before `with_subcollections`, which was added later), and begins with
  `parent_ref = parent_ref or self.db`, then goes through `parent_ref.collection(name)`
  (`get_collection` in [`collection_manager.py`](../../firestore_wrapper/collection_manager.py)).
  The same call then works on a top-level collection or on a subcollection of a document.
- **Keyword arguments through the mixin chain.** Every `__init__` passes its parameters on by name
  with `super().__init__(...)` (`FirestoreDB.__init__` in
  [`core.py`](../../firestore_wrapper/core.py), [`structure.md`](./structure.md#the-mixin-chain)).
- **reST docstrings.** One sentence on what the method does, then `:param name:` for every parameter
  and `:return:` when it returns something (`add_document` in
  [`document_manager.py`](../../firestore_wrapper/document_manager.py)).
- **Wrong arguments raise `ValueError`** before anything is written (`add_document` in
  [`document_manager.py`](../../firestore_wrapper/document_manager.py)).
- **Validation is the caller's callable.** `add_document`, `add_documents_batch` and
  `update_document` take `validator: Validator = None` (`Callable[[dict], None]`, `Validator` in
  [`document_manager.py`](../../firestore_wrapper/document_manager.py)) and call it on the data
  before writing; the validator raises when the data is wrong. `add_data` is the write without one.
- **Batches of at most 500 writes**, Firestore's limit, committed one batch at a time
  (`add_documents_batch` in [`document_manager.py`](../../firestore_wrapper/document_manager.py)).
- **Snapshots or dicts, said in the name.** `get_document` and `get_collection` return Firestore
  snapshots; `get_document_data` and `get_collection_data*` return plain dicts (`doc.to_dict()`).
- **`from __future__ import annotations`** at the top of every module that uses `list[str]` or
  `X | None` in annotations, since the library promises Python 3.7.

## Anti-patterns

Found in the code today. Do not copy them; a pull request that removes one removes its entry here.
These pages name an anti-pattern by its title and a piece of code by its name, never by a number: list
and line numbers change with every merge.

- **`print` instead of logging or raising.** Progress and failures go to standard output, where a
  library's caller cannot catch or silence them: `save_collections_backup` in
  [`backup_manager.py`](../../firestore_wrapper/backup_manager.py), `add_documents_batch` in
  [`document_manager.py`](../../firestore_wrapper/document_manager.py), `validate_data` in
  [`schema_utils.py`](../../firestore_wrapper/schema_utils.py).
- **Errors swallowed.** A failed batch commit is printed and the next batch runs
  (`add_documents_batch` in [`document_manager.py`](../../firestore_wrapper/document_manager.py));
  `validate_data` prints a `SchemaError` and returns `None` whether the data is valid or not
  ([`schema_utils.py`](../../firestore_wrapper/schema_utils.py)). Rule 6 of the standard.
- **I/O in a constructor.** With a `backup_folder`, building a `FirestoreDB` looks for a recent
  backup and, when there is none, reads the collections and writes one (`BackupManager.__init__` in
  [`backup_manager.py`](../../firestore_wrapper/backup_manager.py)).
- **`change_field_name` copies instead of renaming.** It writes the new field but `update` leaves
  the old one in place ([`utility_manager.py`](../../firestore_wrapper/utility_manager.py));
  `change_field_name_for_all_documents` deletes it with `firestore.DELETE_FIELD`.
- **`schema_utils.py` has no `from __future__ import annotations`** but annotates `-> list[KeyInfo]`
  (`get_schema_keys` in [`schema_utils.py`](../../firestore_wrapper/schema_utils.py)), so importing
  it fails on Python 3.7 and 3.8, which `setup.py` promises.
- **`database` documented as a URL.** The docstrings and the README call it a database URL, but
  `firestore.Client(database=...)` takes the database ID (`FirestoreBase.__init__` in
  [`firestore_base.py`](../../firestore_wrapper/firestore_base.py)).
- **Copy-pasted docstrings.** `DocumentManager.__init__` says it initializes the `CollectionManager`
  ([`document_manager.py`](../../firestore_wrapper/document_manager.py)), `BackupManager.__init__`
  the `FirestoreDB` ([`backup_manager.py`](../../firestore_wrapper/backup_manager.py)).
- **Type tables written as `if`/`elif` chains.** `get_data_type_str` and `data_type_to_input_type`
  each map Python types by hand ([`schema_utils.py`](../../firestore_wrapper/schema_utils.py)): one
  mapping per table (rules 5 and 16).
- **A return on one branch only.** `update_document` returns the document name when it creates the
  document and `None` otherwise
  ([`document_manager.py`](../../firestore_wrapper/document_manager.py)).
- **`add_collection` creates nothing.** Firestore creates a collection with its first document;
  `parent_ref.collection(name)` only builds a reference, so `add_collection` and `init_collections`
  have no effect on the server
  ([`collection_manager.py`](../../firestore_wrapper/collection_manager.py)).
- **`UtilityManager` and `BackupManager` have no `parent_ref`.** They work only on top-level
  collections (`change_field_name` in
  [`utility_manager.py`](../../firestore_wrapper/utility_manager.py), `save_collections_backup` in
  [`backup_manager.py`](../../firestore_wrapper/backup_manager.py)), so a backup leaves out every
  subcollection.
- **Boolean flag parameters** (`with_id`, `id_as_name`, `merge_if_existing`, `overwrite`, `verbose`,
  `create_if_missing`, `with_subcollections`, `remove_old_field`) switch what a method does (rule 9).
  They are public API and stay; a new method does not add one.
- **Straight-code slips** (rule 16): a value held only to be returned (`get_collection_data_as_dict`
  in [`collection_manager.py`](../../firestore_wrapper/collection_manager.py)), `else` after a
  `return` (`get_collection_data` in
  [`collection_manager.py`](../../firestore_wrapper/collection_manager.py), `extract_data_type` in
  [`schema_utils.py`](../../firestore_wrapper/schema_utils.py)).
