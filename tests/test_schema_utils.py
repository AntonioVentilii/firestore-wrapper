import unittest

from schema import And, Literal, Optional, Schema

from firestore_wrapper.schema_utils import (
    data_type_to_input_type,
    extract_data_type,
    get_data_type_str,
    get_schema_keys,
)


class EqualToAnything:
    def __eq__(self, other):
        return True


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

    def test_a_yes_or_no_key_is_a_checkbox(self):
        self.assertEqual((get_data_type_str(bool), data_type_to_input_type(bool)), ('bool', 'checkbox'))

    def test_a_literal_key_is_its_name(self):
        schema = Schema({Literal('email', description='where to write'): str, Optional(Literal('age')): int})

        described = [(k.key, k.required, k.input_type) for k in get_schema_keys(schema)]
        self.assertEqual(described, [('email', True, 'email'), ('age', False, 'number')])

    def test_and_is_seen_through_at_every_level(self):
        checked = And(str, len)
        for data_type, name, shown in ((checked, 'str', 'text'), ([checked], 'list[str]', 'list_text'),
                                       (And([checked], len), 'list[str]', 'list_text'),
                                       (And(And(str, len), len), 'str', 'text')):
            with self.subTest(name=name, data_type=data_type):
                self.assertEqual((get_data_type_str(data_type), data_type_to_input_type(data_type)), (name, shown))
                (key,) = get_schema_keys(Schema({'k': data_type}))
                self.assertEqual((key.data_type_str, key.input_type), (name, shown))

    def test_a_float_is_known_inside_and_too(self):
        (key,) = get_schema_keys(Schema({'price': And(And(float, bool), bool)}))

        self.assertTrue(key.is_float)

    def test_an_unknown_type_raises(self):
        for unknown in (dict, {'nested': str}, [], EqualToAnything()):
            for describe in (get_data_type_str, data_type_to_input_type):
                with self.subTest(unknown=unknown, describe=describe.__name__), self.assertRaises(ValueError):
                    describe(unknown)

    def test_a_key_describes_itself(self):
        (key,) = get_schema_keys(Schema({Optional('price'): float}))

        self.assertTrue(key.is_float)
        self.assertEqual(
            str(key),
            "KeyInfo(Key: price, Required: False, Data Type: <class 'float'>, "
            'Data Type Str: float, Input Type: number)',
        )


if __name__ == '__main__':
    unittest.main()
