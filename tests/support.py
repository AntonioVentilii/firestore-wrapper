from __future__ import annotations

from unittest import mock

from firestore_wrapper import FirestoreDB

KEY_FILE_READER = 'firestore_wrapper.firestore_base.service_account.Credentials.from_service_account_file'


def patched_google(test) -> tuple[mock.MagicMock, mock.MagicMock]:
    """The key file reader and the Firestore client class, mocked for one test: no key file, no network."""
    credentials = mock.patch(KEY_FILE_READER)
    client_class = mock.patch('firestore_wrapper.firestore_base.firestore.Client')
    test.addCleanup(credentials.stop)
    test.addCleanup(client_class.stop)
    return credentials.start(), client_class.start()


def database(test, **kwargs) -> tuple[FirestoreDB, mock.MagicMock]:
    """A FirestoreDB on a mocked client, and that client."""
    _, client_class = patched_google(test)
    return FirestoreDB(credentials_path='key.json', **kwargs), client_class.return_value
