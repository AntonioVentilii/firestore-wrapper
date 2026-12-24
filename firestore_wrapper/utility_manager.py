from __future__ import annotations

from google.cloud import firestore
from google.cloud.firestore_v1.field_path import FieldPath

from .firestore_base import FirestoreBase


class UtilityManager(FirestoreBase):

    def __init__(self, credentials_path: str, database: str | None = None):
        """
        Initializes the UtilityManager instance.

        :param credentials_path: Path to the Google Cloud service account credentials JSON file.
        :param database: Optional ID of the Firestore database to use instead of the default one.
        """
        super().__init__(credentials_path=credentials_path, database=database)

    def change_field_name(self, collection_name: str, document_name: str, old_field_name: str,
                          new_field_name: str) -> None:
        """
        Renames a field in a specific document within a collection. The names are of top-level fields, dots included.
        A field that already has the new name is overwritten; a missing one raises KeyError.

        :param collection_name: The name of the collection.
        :param document_name: The name of the document.
        :param old_field_name: The current name of the field.
        :param new_field_name: The new name for the field.
        """
        doc = self._collection_ref(collection_name).document(document_name)
        data = doc.get().to_dict() or {}
        doc.update(_renamed(old_field_name, new_field_name, data[old_field_name]))

    def change_field_name_for_all_documents(self, collection_name: str, old_field_name: str, new_field_name: str,
                                            remove_old_field: bool = True) -> None:  # noqa: FBT001, FBT002
        """
        Renames a field for all documents in a specified collection. The names are of top-level fields, dots included.
        A field that already has the new name is overwritten; documents without the old one are skipped.

        :param collection_name: The name of the collection.
        :param old_field_name: The current name of the field.
        :param new_field_name: The new name for the field.
        :param remove_old_field: If True, the old field name is removed from the documents.
        """
        for doc in self._collection_ref(collection_name).stream():
            data = doc.to_dict() or {}
            if old_field_name not in data:
                continue
            value = data[old_field_name]
            if remove_old_field:
                doc.reference.update(_renamed(old_field_name, new_field_name, value))
            else:
                doc.reference.update({_field_key(new_field_name): value})

    def parse_field_from_string_to_float_for_all_documents(self, collection_name: str, field_name: str) -> None:
        """
        Parses a specified field from string to float for all documents in a collection. Documents without the field, or
        where it is a float already, are skipped. When float() cannot read a value it raises: the documents before it
        are already converted, so correct the value and run again.

        :param collection_name: The name of the collection.
        :param field_name: The name of the field to parse.
        """
        for doc in self._collection_ref(collection_name).stream():
            data = doc.to_dict() or {}
            if field_name not in data or isinstance(data[field_name], float):
                continue
            doc.reference.update({_field_key(field_name): float(data[field_name])})


def _field_key(field_name: str) -> str:
    # update() reads a plain key as a path, so an unquoted 'a.b' would be the field b inside a.
    return FieldPath(field_name).to_api_repr()


def _renamed(old_field_name: str, new_field_name: str, value: object) -> dict:
    # The new name comes last, so renaming a field to its own name keeps it.
    return {_field_key(old_field_name): firestore.DELETE_FIELD, _field_key(new_field_name): value}
