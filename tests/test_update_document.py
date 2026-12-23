import unittest
from unittest import mock

from tests.support import database


class UpdateDocument(unittest.TestCase):
    def setUp(self):
        self.db, client = database(self)
        self.document = client.collection.return_value.document.return_value

    def test_it_updates_the_fields_given(self):
        self.db.update_document('users', 'u1', {'age': 41})

        self.document.update.assert_called_once_with({'age': 41})
        self.document.set.assert_not_called()

    def test_create_if_missing_merges_into_the_document(self):
        self.db.update_document('users', 'u1', {'age': 41}, create_if_missing=True)

        self.document.set.assert_called_once_with({'age': 41}, merge=True)
        self.document.update.assert_not_called()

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

        self.document.update.assert_not_called()
        self.document.set.assert_not_called()


if __name__ == '__main__':
    unittest.main()
