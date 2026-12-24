from __future__ import annotations

from collections import Counter
from typing import Callable, Sequence

from google.cloud.firestore_v1 import DocumentReference, DocumentSnapshot, WriteBatch

from .collection_manager import CollectionManager

Validator = Callable[[dict], None]

# How many documents go in one request, to read or to write.
MAX_BATCH_SIZE = 500


class DocumentManager(CollectionManager):

    def __init__(self, credentials_path: str, database: str | None = None, collections: list[str] | None = None):
        """
        Initializes the DocumentManager instance.

        :param credentials_path: Path to the Google Cloud service account credentials JSON file.
        :param database: Optional ID of the Firestore database to use instead of the default one.
        :param collections: Optional list of collection names to initialize.
        """
        super().__init__(credentials_path=credentials_path, database=database, collections=collections)

    def create_doc_ref(self, collection_name: str, document_name: str | None = None,
                       parent_ref: DocumentReference | None = None) -> DocumentReference:
        """
        Creates a document reference for a specific document in a collection.

        :param collection_name: The name of the collection.
        :param document_name: Optional name of the document. Without one Firestore makes up a unique id; an empty one
            raises ValueError.
        :param parent_ref: Optional parent document reference.

        :return: A DocumentReference object for the specified document.
        """
        if document_name == '':
            raise ValueError('document_name cannot be empty')
        return self._collection_ref(collection_name, parent_ref).document(document_name)

    def add_document(self, collection_name: str, data: dict, document_name: str | None = None, id_as_name: bool = False,  # noqa: FBT001, FBT002, PLR0913
                     validator: Validator | None = None, merge_if_existing: bool = False,  # noqa: FBT001, FBT002
                     parent_ref: DocumentReference | None = None) -> str:
        """
        Adds a new document to a specified collection.

        :param collection_name: The name of the collection.
        :param data: The data for the document as a dictionary.
        :param document_name: Optional specific name for the document. Required if id_as_name is False.
        :param id_as_name: If True, a unique ID will be generated for the document name.
        :param validator: Optional callable that validates the data dictionary.
        :param merge_if_existing: If True, merge data into an existing document instead of overwriting.
        :param parent_ref: Optional parent document reference for the new document.

        :return: The name of the document.
        """
        if not document_name and not id_as_name:
            raise ValueError('document_name must be provided if id_as_name is False')
        if document_name and id_as_name:
            raise ValueError('document_name cannot be given if id_as_name is True')
        if validator:
            validator(data)
        # Without a name Firestore makes up a unique id.
        doc_ref = self.create_doc_ref(collection_name, document_name or None, parent_ref=parent_ref)
        doc_ref.set(data, merge=merge_if_existing)
        return document_name or doc_ref.id

    def add_documents_batch(self, collection_name: str, data_list: list[dict], document_names: list[str] | None = None,  # noqa: PLR0913
                            validator: Validator | None = None, overwrite: bool = False, verbose: bool = False,  # noqa: FBT001, FBT002
                            parent_ref: DocumentReference | None = None) -> None:
        """
        Adds or updates multiple documents in a specified collection using batch operations. Every argument is checked
        before the first write: a wrong name, value or document raises and leaves the collection as it was. A batch that
        Firestore refuses raises too: the batches before it stay written and the ones after it are not sent.

        :param collection_name: The collection to which documents will be added.
        :param data_list: List of data dictionaries for each document.
        :param document_names: Optional list of names for each document. Must match the length of data_list if provided,
            with no name given twice.
        :param validator: Optional callable to validate each document's data.
        :param overwrite: If True, existing documents will be overwritten. If False, they will be ignored.
        :param verbose: If True, print additional information during the operation.
        :param parent_ref: Optional parent document reference.
        """
        names: Sequence[str | None] = [None] * len(data_list) if document_names is None else document_names
        if len(names) != len(data_list):
            raise ValueError('document_names must have a name for each item of data_list')
        if validator:
            for data in data_list:
                validator(data)
        doc_refs = [self.create_doc_ref(collection_name, name, parent_ref=parent_ref) for name in names]
        repeated = [name for name, times in Counter(name for name in names if name).items() if times > 1]
        if repeated:
            raise ValueError(f'document_names has the same name more than once: {repeated}')

        taken = set() if overwrite else self._existing([doc_ref for doc_ref, name in zip(doc_refs, names) if name])
        writes = []
        for doc_ref, data in zip(doc_refs, data_list):
            if doc_ref.path not in taken:
                writes.append((doc_ref, data))
            elif verbose:
                print(f"Document with name '{doc_ref.id}' already exists. Skipping...")

        # Every batch is built, so every value encoded, before the first one is committed.
        batches = [self._batch(writes[i:i + MAX_BATCH_SIZE]) for i in range(0, len(writes), MAX_BATCH_SIZE)]
        for batch_number, batch in enumerate(batches, start=1):
            batch.commit()
            if verbose:
                print(f'Batch {batch_number} write successful.')

    def _batch(self, writes: list[tuple[DocumentReference, dict]]) -> WriteBatch:
        batch = self.db.batch()
        for doc_ref, data in writes:
            batch.set(doc_ref, data)
        return batch

    def _existing(self, doc_refs: list[DocumentReference]) -> set[str]:
        paths: set[str] = set()
        for i in range(0, len(doc_refs), MAX_BATCH_SIZE):
            # No field is asked for: only whether the document is there.
            snapshots = self.db.get_all(doc_refs[i:i + MAX_BATCH_SIZE], field_paths=[])
            paths.update(snapshot.reference.path for snapshot in snapshots if snapshot.exists)
        return paths

    def add_data(self, collection_name: str, data: dict, parent_ref: DocumentReference | None = None) -> None:
        """
        Adds a document with a generated name to a specified collection.

        :param collection_name: The name of the collection.
        :param data: The data for the document as a dictionary.
        :param parent_ref: Optional parent document reference.
        """
        self._collection_ref(collection_name, parent_ref).add(data)

    def get_document(self, collection_name: str, document_name: str,
                     parent_ref: DocumentReference | None = None) -> DocumentSnapshot:
        """
        Retrieves a document from a specified collection.

        :param collection_name: The name of the collection.
        :param document_name: The name of the document to retrieve.
        :param parent_ref: Optional parent document reference.

        :return: A DocumentSnapshot object of the retrieved document.
        """
        return self.create_doc_ref(collection_name, document_name, parent_ref=parent_ref).get()

    def update_document(self, collection_name: str, document_name: str, data: dict, validator: Validator | None = None,  # noqa: PLR0913
                        create_if_missing: bool = False, parent_ref: DocumentReference | None = None) -> str | None:  # noqa: FBT001, FBT002
        """
        Updates a document in a specified collection. A field given is replaced whole, and a dotted name reaches a
        nested field. With create_if_missing the data is merged instead: a map is merged key by key, and a dot is part
        of the name.

        :param collection_name: The name of the collection.
        :param document_name: The name of the document to update.
        :param data: The data to update the document with.
        :param validator: Optional callable to validate the data dictionary.
        :param create_if_missing: If True, create the document if it does not exist.
        :param parent_ref: Optional parent document reference.

        :return: The name of the document with create_if_missing, None without.
        """
        if create_if_missing:
            return self.add_document(collection_name, data, document_name, validator=validator, merge_if_existing=True,
                                     parent_ref=parent_ref)
        if validator:
            validator(data)
        self.create_doc_ref(collection_name, document_name, parent_ref=parent_ref).update(data)
        return None

    def delete_document(self, collection_name: str, document_name: str,
                        parent_ref: DocumentReference | None = None) -> None:
        """
        Deletes a specific document from a collection.

        :param collection_name: The name of the collection containing the document.
        :param document_name: The name of the document to delete.
        :param parent_ref: Optional parent document reference.
        """
        self.create_doc_ref(collection_name, document_name, parent_ref=parent_ref).delete()

    def get_document_names(self, collection_name: str, parent_ref: DocumentReference | None = None) -> list[str]:
        """
        Retrieves the names of all documents in a specified collection.

        :param collection_name: The name of the collection.
        :param parent_ref: Optional parent document reference.

        :return: A list of document names in the specified collection.
        """
        return [doc.id for doc in self._collection_ref(collection_name, parent_ref).stream()]

    def get_document_data(self, collection_name: str, document_name: str, with_id: bool = False,  # noqa: FBT001, FBT002
                          parent_ref: DocumentReference | None = None,
                          with_subcollections: bool = False) -> dict | None:  # noqa: FBT001, FBT002
        """
        Retrieves the data of a specified document in a collection.

        :param collection_name: The name of the collection.
        :param document_name: The name of the document.
        :param with_id: If True, includes the document's ID in the returned dictionary, as 'id': a field with that name
            gives way, and it gives way to a subcollection with that name.
        :param parent_ref: Optional parent document reference.
        :param with_subcollections: If True, includes data for all subcollections, each under its name: a field with the
            same name gives way.

        :return: A dictionary containing the document's data, or None when the document does not exist.
        """
        document = self.create_doc_ref(collection_name, document_name, parent_ref=parent_ref).get()
        return _snapshot_data(document, with_id=with_id, with_subcollections=with_subcollections)


def _snapshot_data(document: DocumentSnapshot, *, with_id: bool, with_subcollections: bool) -> dict | None:
    data = document.to_dict()
    if data is None:
        return None
    if with_id:
        data['id'] = document.id
    if with_subcollections:
        for subcollection in document.reference.collections():
            data[subcollection.id] = {
                sub_document.id: _snapshot_data(sub_document, with_id=with_id, with_subcollections=True)
                for sub_document in subcollection.stream()
            }
    return data
