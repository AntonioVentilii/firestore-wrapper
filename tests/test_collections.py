import unittest

from tests.support import commits, recorded_database

STORED = {
    'users/u1': {'name': 'Ada', 'age': 40},
    'users/u2': {'name': 'Bob', 'age': 20},
    'users/u1/items/i1': {'name': 'oil'},
    'others/o1': {'name': 'jar'},
}


class ReadingACollection(unittest.TestCase):
    def setUp(self):
        self.db, self.api = recorded_database(self, STORED)

    def test_its_data_is_a_list_or_a_dict_by_name(self):
        ada, bob = STORED['users/u1'], STORED['users/u2']

        self.assertEqual(self.db.get_collection_data('users'), [ada, bob])
        self.assertEqual(self.db.get_collection_data_as_dict('users'), {'u1': ada, 'u2': bob})

    def test_its_documents_are_snapshots(self):
        documents = self.db.get_collection('users')

        self.assertEqual([(document.id, document.to_dict()) for document in documents],
                         [('u1', STORED['users/u1']), ('u2', STORED['users/u2'])])

    def test_with_id_puts_the_name_in_the_data(self):
        self.assertEqual(self.db.get_collection_data('others', with_id=True), [{'id': 'o1', 'name': 'jar'}])

    def test_with_id_the_name_wins_over_a_field_called_id(self):
        db, _ = recorded_database(self, {'users/u1': {'id': 7}})

        self.assertEqual(db.get_collection_data('users', with_id=True), [{'id': 'u1'}])
        self.assertEqual(db.get_document_data('users', 'u1', with_id=True), {'id': 'u1'})

    def test_the_names_of_its_documents(self):
        self.assertEqual(self.db.get_document_names('users'), ['u1', 'u2'])

    def test_under_a_parent_it_is_the_collection_of_that_document(self):
        parent = self.db.db.document('users/u1')

        self.assertEqual(self.db.get_collection_data('items', parent_ref=parent), [{'name': 'oil'}])
        self.assertEqual(self.db.get_collection_data('items'), [])

    def test_deleting_it_deletes_its_documents_and_no_other(self):
        self.db.delete_collection('users')

        self.assertEqual(commits(self.api), [[('users/u1', None, None)], [('users/u2', None, None)]])


class QueryingByField(unittest.TestCase):
    def test_the_filter_is_the_field_the_operator_and_the_value(self):
        for arguments, operator in (({}, 'EQUAL'), ({'operator': '>'}, 'GREATER_THAN')):
            with self.subTest(**arguments):
                db, api = recorded_database(self, STORED)

                # The mocked network does not filter: what counts is the filter it is asked for.
                data = db.get_collection_data_by_field('users', 'age', 30, **arguments)

                self.assertEqual(data, [STORED['users/u1'], STORED['users/u2']])

                asked = api.run_query.call_args[1]['request']['structured_query'].where.field_filter
                self.assertEqual((asked.field.field_path, asked.value.integer_value), ('age', 30))
                self.assertEqual(asked.op.name, operator)

    def test_as_snapshots_the_operator_is_equality_unless_given(self):
        db, api = recorded_database(self, STORED)

        documents = list(db.get_collection_document_by_field('users', 'age', 30))

        self.assertEqual([document.id for document in documents], ['u1', 'u2'])
        asked = api.run_query.call_args[1]['request']['structured_query'].where.field_filter
        self.assertEqual(asked.op.name, 'EQUAL')


if __name__ == '__main__':
    unittest.main()
