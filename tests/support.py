from __future__ import annotations

from unittest import mock

from google.auth.credentials import AnonymousCredentials
from google.cloud.firestore import Client
from google.cloud.firestore_v1 import _helpers, types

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


def snapshot(name, data, **subcollections) -> mock.MagicMock:
    """A document as Firestore returns it, with the documents of its subcollections."""
    document = mock.MagicMock(id=name)
    document.to_dict.return_value = data
    document.reference.collections.return_value = [
        mock.MagicMock(id=key, stream=mock.Mock(return_value=documents)) for key, documents in subcollections.items()
    ]
    return document


ROOT = 'projects/p/databases/(default)/documents/'


def recorded_database(test, stored=None) -> tuple[FirestoreDB, mock.MagicMock]:
    """A FirestoreDB on the real client, over the documents given by path, and the network API it calls, a mock."""
    documents = {
        ROOT + path: types.Document(name=ROOT + path, fields=_helpers.encode_dict(data))
        for path, data in (stored or {}).items()
    }

    def batch_get(request, **_):
        return iter(
            [
                types.BatchGetDocumentsResponse({'found': documents[name]} if name in documents else {'missing': name})
                for name in request['documents']
            ]
        )

    def run_query(request, **_):
        collection = f'{request["parent"]}/{request["structured_query"].from_[0].collection_id}/'
        return iter(
            [types.RunQueryResponse(document=document) for name, document in documents.items()
             if name.startswith(collection) and '/' not in name[len(collection):]]
        )

    def list_documents(request, **_):
        collection = f'{request["parent"]}/{request["collection_id"]}/'
        names = dict.fromkeys(collection + name[len(collection):].split('/')[0]
                              for name in documents if name.startswith(collection))
        return [types.Document(name=name) for name in names]

    def list_collection_ids(request, **_):
        parent = f'{request["parent"]}/'
        return list(dict.fromkeys(name[len(parent):].split('/')[0] for name in documents if name.startswith(parent)))

    db, _ = database(test)
    db.db = Client(project='p', credentials=AnonymousCredentials())
    api = db.db._firestore_api_internal = mock.MagicMock()
    api.batch_get_documents.side_effect = batch_get
    api.run_query.side_effect = run_query
    api.list_documents.side_effect = list_documents
    api.list_collection_ids.side_effect = list_collection_ids
    api.commit.return_value.write_results = [mock.MagicMock()]
    return db, api


def commits(api) -> list:
    """Each commit that reached Firestore, as a list of (path, update mask, fields); a deletion has neither."""
    return [
        [
            (write.delete[len(ROOT):], None, None)
            if write.delete
            else (
                write.update.name[len(ROOT):],
                sorted(write.update_mask.field_paths),
                _helpers.decode_dict(write.update.fields, None),
            )
            for write in request['writes']
        ]
        for request in (call[1]['request'] for call in api.commit.call_args_list)
    ]
