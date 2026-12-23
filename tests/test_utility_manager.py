import unittest

from google.cloud import firestore

from tests.support import database


class ChangeFieldName(unittest.TestCase):
    def setUp(self):
        self.db, client = database(self)
        self.document = client.collection.return_value.document.return_value
        self.document.get.return_value.to_dict.return_value = {'mail': 'a@b.c', 'age': 3}

    def test_the_value_moves_to_the_new_name_and_the_old_field_goes(self):
        self.db.change_field_name('users', 'u1', 'mail', 'email')

        self.document.update.assert_called_once_with({'mail': firestore.DELETE_FIELD, 'email': 'a@b.c'})

    def test_a_field_renamed_to_its_own_name_stays(self):
        self.db.change_field_name('users', 'u1', 'mail', 'mail')

        self.document.update.assert_called_once_with({'mail': 'a@b.c'})

    def test_a_missing_field_raises_and_writes_nothing(self):
        with self.assertRaises(KeyError):
            self.db.change_field_name('users', 'u1', 'phone', 'mobile')

        self.document.update.assert_not_called()


if __name__ == '__main__':
    unittest.main()
