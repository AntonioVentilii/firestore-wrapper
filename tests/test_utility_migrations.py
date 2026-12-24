import unittest

from tests.support import commits, recorded_database

STORED = {
    'items/i1': {'price': '3.5', 'name': 'oil'},
    'items/i2': {'name': 'jar'},
    'others/i1': {'price': '9'},
}


class EveryDocumentOfACollection(unittest.TestCase):
    def setUp(self):
        self.db, self.api = recorded_database(self, STORED)

    def test_a_rename_is_one_write_of_the_renamed_field(self):
        self.db.change_field_name_for_all_documents('items', 'price', 'cost')

        # A field in the mask and not among the fields is deleted.
        self.assertEqual(commits(self.api), [[('items/i1', ['cost', 'price'], {'cost': '3.5'})]])

    def test_a_rename_can_keep_the_old_field(self):
        self.db.change_field_name_for_all_documents('items', 'price', 'cost', remove_old_field=False)

        self.assertEqual(commits(self.api), [[('items/i1', ['cost'], {'cost': '3.5'})]])

    def test_a_field_renamed_to_its_own_name_stays(self):
        self.db.change_field_name_for_all_documents('items', 'price', 'price')

        self.assertEqual(commits(self.api), [[('items/i1', ['price'], {'price': '3.5'})]])

    def test_a_dot_is_part_of_the_name(self):
        db, api = recorded_database(self, {'items/i1': {'a.b': '1', 'a': {'b': '2'}}})

        db.change_field_name_for_all_documents('items', 'a.b', 'c')
        db.parse_field_from_string_to_float_for_all_documents('items', 'a.b')

        db.change_field_name_for_all_documents('items', 'a.b', 'c.d', remove_old_field=False)

        self.assertEqual(
            commits(api),
            [
                [('items/i1', ['`a.b`', 'c'], {'c': '1'})],
                [('items/i1', ['`a.b`'], {'a.b': 1.0})],
                [('items/i1', ['`c.d`'], {'c.d': '1'})],
            ],
        )

    def test_a_parse_to_float_writes_that_field_alone(self):
        self.db.parse_field_from_string_to_float_for_all_documents('items', 'price')

        self.assertEqual(commits(self.api), [[('items/i1', ['price'], {'price': 3.5})]])

    def test_a_value_that_is_no_number_raises_after_the_ones_before_it(self):
        db, api = recorded_database(
            self, {'items/i0': {'price': '1'}, 'items/i1': {'price': 'free'}, 'items/i2': {'price': '3'}}
        )

        with self.assertRaises(ValueError):
            db.parse_field_from_string_to_float_for_all_documents('items', 'price')

        self.assertEqual(commits(api), [[('items/i0', ['price'], {'price': 1.0})]])

    def test_a_field_already_parsed_is_not_written_again(self):
        db, api = recorded_database(self, {'items/i1': {'price': 3.5}})

        db.parse_field_from_string_to_float_for_all_documents('items', 'price')

        self.assertEqual(commits(api), [])


if __name__ == '__main__':
    unittest.main()
