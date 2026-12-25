# Reusability

Everything the package already offers. Search here, then in the code, before writing a new method or
helper (rule 4 of the standard); add a line here when you add something others could use.

The collection, document and query methods take `parent_ref` to work under a document
([`patterns.md`](./patterns.md)); the `UtilityManager` ones reach a subcollection by its path
(`users/u1/items`) and a backup takes top-level collections, each with everything below it.

## Client

| Name | Where | What |
| ---- | ----- | ---- |
| `FirestoreDB` | [`core.py`](../../firestore_wrapper/core.py) | The one class users build; every method below |
| `self.db` | [`firestore_base.py`](../../firestore_wrapper/firestore_base.py) | The `google.cloud.firestore.Client`, on the project of the credentials file |
| `self._collection_ref` | [`firestore_base.py`](../../firestore_wrapper/firestore_base.py) | A collection of the database or, with `parent_ref`, of a document; for the managers' own use |
| `self.credentials` | [`firestore_base.py`](../../firestore_wrapper/firestore_base.py) | The service account credentials read from `credentials_path` |

## Collections, `CollectionManager`

[`collection_manager.py`](../../firestore_wrapper/collection_manager.py)

| Method | What |
| ------ | ---- |
| `add_collection`, `init_collections` | Build collection references (no write: "`add_collection` creates nothing" in `patterns.md`) |
| `get_collection` | The documents of a collection, as snapshots |
| `get_collection_data` | Their data as a list of dicts, with the id when `with_id` |
| `get_collection_data_as_dict` | Their data keyed by document id |
| `get_collection_size` | How many documents, counted by Firestore without reading them |
| `get_collection_names` | The names of the collections |
| `delete_collection` | Delete every document of a collection, not their subcollections |

## Documents, `DocumentManager`

[`document_manager.py`](../../firestore_wrapper/document_manager.py)

| Name | What |
| ---- | ---- |
| `Validator` | `Callable[[dict], None]`: the type of the `validator` parameters |
| `MAX_BATCH_SIZE` | How many documents `add_documents_batch` reads or writes in one request |
| `create_doc_ref` | A `DocumentReference` for a name in a collection |
| `add_document` | Write one document under a name or a generated id; validates, can merge |
| `add_documents_batch` | Write many documents in batches, checked before the first write; skips existing names unless `overwrite` |
| `add_data` | Add a document with a generated id, no checks |
| `get_document` | One document, as a snapshot |
| `get_document_data` | One document's data, with its id and its subcollections on request; `None` when it does not exist |
| `get_document_names` | The ids of a collection's documents |
| `update_document` | Update fields and return the document name; creates the document when `create_if_missing` |
| `delete_document` | Delete one document |

## Queries, `QueryManager`

[`query_manager.py`](../../firestore_wrapper/query_manager.py)

| Method | What |
| ------ | ---- |
| `get_collection_document_by_field` | Snapshots where `field operator value` (`'=='` by default) |
| `get_collection_data_by_field` | The same, as a list of dicts |

## Migrations, `UtilityManager`

[`utility_manager.py`](../../firestore_wrapper/utility_manager.py)

| Method | What |
| ------ | ---- |
| `change_field_name` | Rename a field in one document |
| `change_field_name_for_all_documents` | Rename a field in every document of a collection |
| `parse_field_from_string_to_float_for_all_documents` | Convert a field to `float` in every document |

## Backups, `BackupManager`

[`backup_manager.py`](../../firestore_wrapper/backup_manager.py)

| Name | What |
| ---- | ---- |
| `backup_folder` | The folder, with `~` expanded |
| `collections_to_backup` | The collections given to the constructor: what a backup holds unless asked otherwise |
| `save_collections_backup` | Write each collection to `<backup_folder>/db_backup/<YYYY-MM-DD HHMMSS>/<collection>.json` and what is below its documents, by path, to `subcollections/<collection>.json` there; the folder appears only when every collection is in, and only the user who made it can open it |
| `BACKUPS_FOLDER`, `BACKUP_NAME_FORMAT` | The subfolder that holds the backups and the date format of their names |
| `SUBCOLLECTIONS_FOLDER` | The subfolder of a backup that holds the files of the subcollections |
| `ensure_backup` | Back up when the latest backup is older than `max_days`; one of only some collections counts too, so each set of collections, and each database, needs its own `backup_folder` |

## Schemas, `schema_utils`

[`schema_utils.py`](../../firestore_wrapper/schema_utils.py), on the `schema` package; not exported
by `__init__.py`, imported as `firestore_wrapper.schema_utils`.

| Name | What |
| ---- | ---- |
| `validate_data` | Validate a dict against a `Schema` (prints the result and returns it as a `bool`) |
| `get_schema_keys` | A `KeyInfo` for each key of a `Schema` |
| `KeyInfo` | A key's name, `value`, `required`, `data_type`, `is_float`, `data_type_str`, `input_type` |
| `INPUT_TYPES` | The known data types, each with its HTML input type |
| `extract_data_type` | The type inside an `And(...)` |
| `get_data_type_str` | `str`, `int`, `float`, `bool`, `list[...]` as a string |
| `data_type_to_input_type` | The HTML input type for a data type |
