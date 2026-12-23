import unittest
from unittest import mock

from tests.support import database


def snapshot(name, data) -> mock.MagicMock:
    document = mock.MagicMock(id=name)
    document.to_dict.return_value = data
    return document


class ReadingACollection(unittest.TestCase):
    def setUp(self):
        self.db, self.client = database(self)
        self.documents = [snapshot('u1', {'name': 'Ada'}), snapshot('u2', {'name': 'Bob'})]
        self.client.collection.return_value.stream.return_value = self.documents

    def test_its_data_is_a_list_or_a_dict_by_name(self):
        self.assertEqual(self.db.get_collection_data('users'), [{'name': 'Ada'}, {'name': 'Bob'}])
        self.assertEqual(self.db.get_collection_data_as_dict('users'), {'u1': {'name': 'Ada'}, 'u2': {'name': 'Bob'}})

    def test_with_id_puts_the_name_in_the_data(self):
        data = self.db.get_collection_data('users', with_id=True)

        self.assertEqual(data, [{'id': 'u1', 'name': 'Ada'}, {'id': 'u2', 'name': 'Bob'}])

    def test_the_names_of_its_documents(self):
        self.assertEqual(self.db.get_document_names('users'), ['u1', 'u2'])

    def test_deleting_it_deletes_each_document(self):
        self.db.delete_collection('users')

        for document in self.documents:
            document.reference.delete.assert_called_once_with()

    def test_the_names_of_the_collections(self):
        self.client.collections.return_value = [mock.MagicMock(id='users'), mock.MagicMock(id='orders')]

        self.assertEqual(self.db.get_collection_names(), ['users', 'orders'])


class QueryingByField(unittest.TestCase):
    def test_the_filter_is_the_field_the_operator_and_the_value(self):
        db, client = database(self)
        where = client.collection.return_value.where
        where.return_value.stream.return_value = [snapshot('u1', {'age': 40})]

        self.assertEqual(db.get_collection_data_by_field('users', 'age', 30, operator='>'), [{'age': 40}])
        asked = where.call_args.kwargs['filter']
        self.assertEqual((asked.field_path, asked.op_string, asked.value), ('age', '>', 30))


if __name__ == '__main__':
    unittest.main()
