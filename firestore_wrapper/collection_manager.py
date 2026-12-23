from __future__ import annotations

from google.cloud.firestore_v1 import DocumentReference, DocumentSnapshot

from .firestore_base import FirestoreBase


class CollectionManager(FirestoreBase):

    def __init__(self, credentials_path: str, database: str = None, collections: list[str] = None):
        """
        Initializes the CollectionManager instance.

        :param credentials_path: Path to the Google Cloud service account credentials JSON file.
        :param database: Optional ID of the Firestore database to use instead of the default one.
        :param collections: Optional list of collection names to initialize.
        """
        super().__init__(credentials_path=credentials_path, database=database)
        if collections:
            self.init_collections(collections)

    def add_collection(self, collection_name: str, parent_ref: DocumentReference = None):
        """
        Builds the reference of a collection. Nothing is written: Firestore creates a collection with its first
        document.

        :param collection_name: The name of the collection.
        :param parent_ref: Optional reference of the document that holds the collection.
        """
        parent_ref = parent_ref or self.db  # type: ignore[assignment]
        parent_ref.collection(collection_name)  # type: ignore[union-attr]

    def init_collections(self, collections: list[str], parent_ref: DocumentReference = None):
        """
        Calls add_collection for each name. Nothing is written.

        :param collections: A list of collection names.
        :param parent_ref: Optional reference of the document that holds the collections.
        """
        for collection in collections:
            self.add_collection(collection, parent_ref=parent_ref)

    def get_collection(self, collection_name: str, parent_ref: DocumentReference = None) -> list[DocumentSnapshot]:
        """
        Retrieves all documents from a specified collection.

        :param collection_name: The name of the collection to retrieve documents from.
        :param parent_ref: Optional reference of the document that holds the collection.

        :return: A list of DocumentSnapshot objects for each document in the collection.
        """
        parent_ref = parent_ref or self.db  # type: ignore[assignment]
        return parent_ref.collection(collection_name).get()  # type: ignore[union-attr]

    def delete_collection(self, collection_name: str, parent_ref: DocumentReference = None):
        """
        Deletes every document of a collection. The subcollections of those documents stay.

        :param collection_name: The name of the collection to delete.
        :param parent_ref: Optional reference of the document that holds the collection.
        """
        parent_ref = parent_ref or self.db  # type: ignore[assignment]
        docs = parent_ref.collection(collection_name).stream()  # type: ignore[union-attr]
        for doc in docs:
            doc.reference.delete()

    def get_collection_size(self, collection_name: str, parent_ref: DocumentReference = None) -> int:
        """
        Returns the number of documents in a collection.

        :param collection_name: The name of the collection.
        :param parent_ref: Optional reference of the document that holds the collection.

        :return: The number of documents in the specified collection.
        """
        parent_ref = parent_ref or self.db  # type: ignore[assignment]
        return len(parent_ref.collection(collection_name).get())  # type: ignore[union-attr]

    def get_collection_names(self, parent_ref: DocumentReference = None) -> list[str]:
        """
        Retrieves the names of the collections of the database, or of a document.

        :param parent_ref: Optional reference of the document that holds the collections.

        :return: A list of collection names.
        """
        parent_ref = parent_ref or self.db  # type: ignore[assignment]
        return [collection.id for collection in parent_ref.collections()]  # type: ignore[union-attr]

    def get_collection_data(self, collection_name: str, with_id: bool = False,  # noqa: FBT001, FBT002
                            parent_ref: DocumentReference = None) -> list[dict]:
        """
        Retrieves data for all documents in a specified collection.

        :param collection_name: The name of the collection.
        :param with_id: If True, includes each document's ID with its data.
        :param parent_ref: Optional reference of the document that holds the collection.

        :return: A list of dictionaries, each containing data for a document in the collection.
        """
        parent_ref = parent_ref or self.db  # type: ignore[assignment]
        collection = parent_ref.collection(collection_name).stream()  # type: ignore[union-attr]
        if with_id:
            return [{'id': doc.id, **doc.to_dict()} for doc in collection]
        else:
            return [doc.to_dict() for doc in collection]

    def get_collection_data_as_dict(self, collection_name: str, parent_ref: DocumentReference = None) -> dict:
        """
        Retrieves data for all documents in a specified collection, organized as a dictionary.

        :param collection_name: The name of the collection.
        :param parent_ref: Optional reference of the document that holds the collection.

        :return: A dictionary with document IDs as keys and document data dictionaries as values.
        """
        parent_ref = parent_ref or self.db  # type: ignore[assignment]
        collection = parent_ref.collection(collection_name).stream()  # type: ignore[union-attr]
        ret = {doc.id: doc.to_dict() for doc in collection}
        return ret
