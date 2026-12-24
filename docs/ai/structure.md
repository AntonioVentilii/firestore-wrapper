# Structure

One flat package, [`firestore_wrapper/`](../../firestore_wrapper/), with one module per manager and no
subpackages. The tests are in [`tests/`](../../tests/).

## The mixin chain

`FirestoreDB` ([`core.py`](../../firestore_wrapper/core.py)) adds nothing of its own: it inherits
every manager. Its method resolution order is

```
FirestoreDB -> BackupManager -> DocumentManager -> CollectionManager -> QueryManager -> UtilityManager -> FirestoreBase
```

Only `BackupManager`, `CollectionManager` and `FirestoreBase` have an `__init__`; the other classes take
the one after them in the chain. Each `__init__` takes keyword arguments and passes them on with `super().__init__(...)`
(`CollectionManager.__init__` in [`collection_manager.py`](../../firestore_wrapper/collection_manager.py)), so `FirestoreBase`
builds the client once and every manager shares `self.db`. A class that drops a keyword or calls a
base class by name breaks the chain for the classes after it (the history has one such fix,
"wrong inheritance in class DocumentManager").

## Where new code goes

| New code | Module |
| -------- | ------ |
| Credentials, the client, anything every manager needs | `firestore_base.py` |
| A whole collection: list, read, count, delete | `collection_manager.py` |
| One document or a batch of documents | `document_manager.py` |
| A query (`where`, ordering, limits) | `query_manager.py` |
| A migration over the documents of a collection (rename, convert a field) | `utility_manager.py` |
| Backups | `backup_manager.py` |
| Helpers on a `schema.Schema`, independent of Firestore | `schema_utils.py` |

A new manager is a new module and a new base of `FirestoreDB`: ask Antonio first (rule 7 of the
standard). `core.py` and `__init__.py` only combine and export; they hold no logic.

## Direction of imports

```
core -> backup_manager, document_manager, query_manager, utility_manager
backup_manager, document_manager -> collection_manager -> firestore_base
query_manager, utility_manager -> firestore_base
schema_utils -> schema (no import from this package)
```

A manager never imports `core`, and `firestore_base` imports only Google's packages. A manager may
call a method of another one through `self` only when that one is a base of it (`BackupManager`
uses `get_collection_names` and `get_collection_data_as_dict` of `CollectionManager`; `DocumentManager`
inherits from it too and uses none of its methods).
