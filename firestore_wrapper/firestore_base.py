from __future__ import annotations

from google.cloud import firestore
from google.cloud.firestore_v1 import CollectionReference, DocumentReference
from google.oauth2 import service_account


class FirestoreBase:

    def __init__(self, credentials_path: str, database: str | None = None):
        """
        Initializes the FirestoreBase instance, on the project of the credentials file.

        :param credentials_path: Path to the Google Cloud service account credentials JSON file.
        :param database: Optional ID of the Firestore database to use instead of the default one.
        """
        self.credentials = service_account.Credentials.from_service_account_file(credentials_path)
        # Without a project the client takes the one of GOOGLE_CLOUD_PROJECT, before the one the key is of.
        self.db = firestore.Client(project=self.credentials.project_id, credentials=self.credentials, database=database)

    def _collection_ref(self, collection_name: str, parent_ref: DocumentReference | None = None) -> CollectionReference:
        """
        A collection of the database, or of a document when parent_ref is given.
        """
        return (parent_ref or self.db).collection(collection_name)
