import unittest
from unittest import mock

from tests.support import commits, recorded_database


class AddingADocument(unittest.TestCase):
    def setUp(self):
        self.db, self.api = recorded_database(self)

    def test_id_as_name_makes_up_a_name_and_gives_it_back(self):
        names = {self.db.add_document('users', {'age': 40}, id_as_name=True) for _ in range(2)}

        self.assertEqual({path for ((path, _, _),) in commits(self.api)}, {f'users/{name}' for name in names})
        self.assertEqual({len(name) for name in names}, {20})

    def test_a_name_together_with_id_as_name_raises_and_writes_nothing(self):
        with self.assertRaises(ValueError):
            self.db.add_document('users', {'age': 40}, document_name='u1', id_as_name=True)

        self.assertEqual(commits(self.api), [])

    def test_a_name_with_slashes_comes_back_whole(self):
        name = self.db.add_document('users', {'n': 1}, document_name='u1/items/i1')

        self.assertEqual(name, 'u1/items/i1')
        self.assertEqual(commits(self.api), [[('users/u1/items/i1', [], {'n': 1})]])


class ReadingADocument(unittest.TestCase):
    def setUp(self):
        self.db, self.api = recorded_database(self, {'users/u1': {'name': 'Ada'}, 'users/empty': {}})

    def test_as_a_snapshot(self):
        document = self.db.get_document('users', 'u1')

        self.assertEqual((document.id, document.to_dict()), ('u1', {'name': 'Ada'}))

    def test_as_data_with_its_name_when_asked(self):
        self.assertEqual(self.db.get_document_data('users', 'u1'), {'name': 'Ada'})
        self.assertEqual(self.db.get_document_data('users', 'u1', with_id=True), {'name': 'Ada', 'id': 'u1'})
        self.api.list_collection_ids.assert_not_called()

    def test_an_empty_document_is_not_a_missing_one(self):
        self.assertEqual(self.db.get_document_data('users', 'empty'), {})
        self.assertIsNone(self.db.get_document_data('users', 'nobody'))


class AddingData(unittest.TestCase):
    def test_the_data_goes_under_a_name_made_up(self):
        db, api = recorded_database(self)

        db.add_data('users', {'age': 40})

        (((path, _, fields),),) = commits(api)
        self.assertRegex(path, '^users/[A-Za-z0-9]{20}$')
        self.assertEqual(fields, {'age': 40})


class UpdatingADocument(unittest.TestCase):
    def setUp(self):
        self.db, self.api = recorded_database(self)

    def test_a_field_given_is_replaced_and_a_dot_reaches_a_nested_one(self):
        name = self.db.update_document('users', 'u1', {'address': {'city': 'Pisa'}, 'work.city': 'Lucca'})

        self.assertEqual(name, 'u1')
        fields = {'address': {'city': 'Pisa'}, 'work': {'city': 'Lucca'}}
        self.assertEqual(commits(self.api), [[('users/u1', ['address', 'work.city'], fields)]])

    def test_create_if_missing_merges_key_by_key(self):
        self.db.update_document('users', 'u1', {'address': {'city': 'Pisa'}}, create_if_missing=True)

        self.assertEqual(commits(self.api), [[('users/u1', ['address.city'], {'address': {'city': 'Pisa'}})]])

    def test_create_if_missing_writes_under_the_parent_and_gives_the_name(self):
        parent = self.db.db.document('users/u1')

        name = self.db.update_document('items', 'i1', {'n': 1}, create_if_missing=True, parent_ref=parent)

        self.assertEqual(name, 'i1')
        self.assertEqual(commits(self.api), [[('users/u1/items/i1', ['n'], {'n': 1})]])

    def test_the_validator_stops_the_write(self):
        for create_if_missing in (False, True):
            validator = mock.Mock(side_effect=ValueError('age'))
            with self.subTest(create_if_missing=create_if_missing):
                with self.assertRaises(ValueError):
                    self.db.update_document(
                        'users', 'u1', {'age': -1}, validator=validator, create_if_missing=create_if_missing
                    )

                validator.assert_called_once_with({'age': -1})

        self.assertEqual(commits(self.api), [])


if __name__ == '__main__':
    unittest.main()
