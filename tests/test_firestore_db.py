import unittest
from unittest import mock

from google.cloud.firestore_v1 import DocumentReference

from firestore_wrapper import FirestoreDB
from tests.support import database, patched_google


class TheClient(unittest.TestCase):
    def test_it_is_built_once_for_the_database_asked(self):
        credentials, client_class = patched_google(self)

        FirestoreDB(credentials_path='key.json', database='orders')

        credentials.assert_called_once_with('key.json')
        client_class.assert_called_once_with(credentials=credentials.return_value, database='orders')


class AddDocument(unittest.TestCase):
    def test_it_writes_the_data_under_the_name_given(self):
        db, client = database(self)

        name = db.add_document('users', {'email': 'a@b.c'}, document_name='u1')

        self.assertEqual(name, 'u1')
        client.collection.assert_called_with('users')
        client.collection.return_value.document.assert_called_with('u1')
        document = client.collection.return_value.document.return_value
        document.set.assert_called_once_with({'email': 'a@b.c'}, merge=False)

    def test_without_a_name_it_raises_and_writes_nothing(self):
        db, client = database(self)

        with self.assertRaises(ValueError):
            db.add_document('users', {'email': 'a@b.c'})

        client.collection.return_value.document.return_value.set.assert_not_called()

    def test_the_validator_sees_the_data_before_the_write(self):
        db, client = database(self)
        validator = mock.Mock(side_effect=ValueError('bad data'))

        with self.assertRaises(ValueError):
            db.add_document('users', {'email': 'x'}, document_name='u1', validator=validator)

        validator.assert_called_once_with({'email': 'x'})
        client.collection.return_value.document.return_value.set.assert_not_called()


class ParentRef(unittest.TestCase):
    def test_a_document_under_a_parent_is_read_from_the_parent(self):
        db, client = database(self)
        parent = mock.MagicMock()
        parent.collection.return_value.document.return_value.get.return_value.to_dict.return_value = {'n': 1}

        data = db.get_document_data('items', 'i1', parent_ref=parent)

        self.assertEqual(data, {'n': 1})
        parent.collection.assert_called_once_with('items')
        client.collection.assert_not_called()


class MissingDocument(unittest.TestCase):
    def test_its_data_is_none_whatever_is_asked_with_it(self):
        db, client = database(self)
        document = client.collection.return_value.document.return_value
        document.get.return_value.to_dict.return_value = None
        document.collections.return_value = [mock.MagicMock(id='items')]

        for asked in ({}, {'with_id': True}, {'with_subcollections': True}):
            with self.subTest(**asked):
                self.assertIsNone(db.get_document_data('users', 'u1', **asked))


class AddDocumentsBatch(unittest.TestCase):
    def test_more_than_500_documents_go_in_two_batches(self):
        db, client = database(self)
        client.collection.return_value.stream.return_value = []

        db.add_documents_batch('users', [{'n': n} for n in range(501)])

        batches = client.batch.return_value
        self.assertEqual(client.batch.call_count, 2)
        self.assertEqual(batches.set.call_count, 501)
        self.assertEqual(batches.commit.call_count, 2)

    def test_documents_under_a_parent_go_in_a_batch_of_the_client(self):
        db, client = database(self)
        parent = mock.MagicMock(spec=DocumentReference)
        parent.collection.return_value.stream.return_value = []

        db.add_documents_batch('items', [{'n': 1}], document_names=['i1'], parent_ref=parent)

        document = parent.collection.return_value.document
        document.assert_called_once_with('i1')
        client.batch.return_value.set.assert_called_once_with(document.return_value, {'n': 1})
        client.batch.return_value.commit.assert_called_once_with()


if __name__ == '__main__':
    unittest.main()
