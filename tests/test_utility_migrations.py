import unittest
from unittest import mock

from google.cloud import firestore

from tests.support import database


def snapshot(data) -> mock.MagicMock:
    doc = mock.MagicMock()
    doc.to_dict.return_value = data
    return doc


class EveryDocumentOfACollection(unittest.TestCase):
    def setUp(self):
        self.db, client = database(self)
        self.with_field = snapshot({'price': '3.5', 'name': 'oil'})
        self.without_field = snapshot({'name': 'jar'})
        client.collection.return_value.stream.return_value = [self.with_field, self.without_field]

    def test_a_rename_is_one_write_of_the_renamed_field(self):
        self.db.change_field_name_for_all_documents('items', 'price', 'cost')

        self.with_field.reference.update.assert_called_once_with({'price': firestore.DELETE_FIELD, 'cost': '3.5'})
        self.without_field.reference.update.assert_not_called()

    def test_a_rename_can_keep_the_old_field(self):
        self.db.change_field_name_for_all_documents('items', 'price', 'cost', remove_old_field=False)

        self.with_field.reference.update.assert_called_once_with({'cost': '3.5'})

    def test_a_field_renamed_to_its_own_name_stays(self):
        self.db.change_field_name_for_all_documents('items', 'price', 'price')

        self.with_field.reference.update.assert_called_once_with({'price': '3.5'})

    def test_a_parse_to_float_writes_that_field_alone(self):
        self.db.parse_field_from_string_to_float_for_all_documents('items', 'price')

        self.with_field.reference.update.assert_called_once_with({'price': 3.5})
        self.without_field.reference.update.assert_not_called()


if __name__ == '__main__':
    unittest.main()
