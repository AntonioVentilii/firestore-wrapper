import unittest

from schema import And, Optional, Schema

from firestore_wrapper.schema_utils import extract_data_type, get_data_type_str, get_schema_keys


class SchemaKeys(unittest.TestCase):
    def test_each_key_says_its_type_whether_it_is_required_and_its_input(self):
        keys = get_schema_keys(Schema({'email': str, Optional('age'): int, 'price': float, 'tags': [str]}))

        described = [(k.key, k.required, k.data_type_str, k.input_type) for k in keys]
        self.assertEqual(
            described,
            [
                ('email', True, 'str', 'email'),
                ('age', False, 'int', 'number'),
                ('price', True, 'float', 'number'),
                ('tags', True, 'list[str]', 'list_text'),
            ],
        )

    def test_the_type_inside_an_and_is_the_data_type(self):
        self.assertIs(extract_data_type(And(int, lambda n: n > 0)), int)

    def test_an_unknown_type_raises(self):
        with self.assertRaises(ValueError):
            get_data_type_str(dict)


if __name__ == '__main__':
    unittest.main()
