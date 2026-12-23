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


class UpdatingADocument(unittest.TestCase):
    def setUp(self):
        self.db, self.api = recorded_database(self)

    def test_a_field_given_is_replaced_and_a_dot_reaches_a_nested_one(self):
        self.db.update_document('users', 'u1', {'address': {'city': 'Pisa'}, 'work.city': 'Lucca'})

        fields = {'address': {'city': 'Pisa'}, 'work': {'city': 'Lucca'}}
        self.assertEqual(commits(self.api), [[('users/u1', ['address', 'work.city'], fields)]])

    def test_create_if_missing_merges_key_by_key(self):
        self.db.update_document('users', 'u1', {'address': {'city': 'Pisa'}}, create_if_missing=True)

        self.assertEqual(commits(self.api), [[('users/u1', ['address.city'], {'address': {'city': 'Pisa'}})]])

    def test_the_validator_stops_the_write(self):
        for create_if_missing in (False, True):
            with self.subTest(create_if_missing=create_if_missing), self.assertRaises(ValueError):
                self.db.update_document(
                    'users',
                    'u1',
                    {'age': -1},
                    validator=mock.Mock(side_effect=ValueError('age')),
                    create_if_missing=create_if_missing,
                )

        self.assertEqual(commits(self.api), [])


if __name__ == '__main__':
    unittest.main()
