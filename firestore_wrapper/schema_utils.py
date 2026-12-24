from __future__ import annotations

from schema import And, Optional, Schema, SchemaError

# The types a schema key can have, each with its HTML input type.
INPUT_TYPES = {str: 'text', int: 'number', float: 'number', bool: 'checkbox'}


def validate_data(data: dict, data_schema: Schema) -> bool:
    """
    Validates data against a schema and prints the result.

    :param data: The data as a dictionary.
    :param data_schema: The schema.

    :return: True when the data is valid, False when it is not.
    """
    try:
        data_schema.validate(data)
    except SchemaError as e:
        print('Data is invalid:', str(e))
        return False
    print('Data is valid.')
    return True


def extract_data_type(data_type: object) -> object:
    """
    Gives the type a schema asks for, inside And too.

    :param data_type: The value of a schema key.

    :return: The type.
    """
    while isinstance(data_type, And):
        data_type = data_type.args[0]
    return data_type


def get_data_type_str(data_type: object) -> str:
    """
    Names a data type. An unknown one raises ValueError.

    :param data_type: str, int, float, bool or a list, described by its first type.

    :return: The name, such as 'int' or 'list[str]'.
    """
    return _describe(data_type, 'list[{}]', {known: known.__name__ for known in INPUT_TYPES})


def data_type_to_input_type(data_type: object) -> str:
    """
    Gives the HTML input type for a data type. An unknown one raises ValueError.

    :param data_type: str, int, float, bool or a list, described by its first type.

    :return: The input type, such as 'number' or 'list_text'.
    """
    return _describe(data_type, 'list_{}', INPUT_TYPES)


def _describe(data_type: object, list_form: str, names: dict[type, str]) -> str:
    data_type = extract_data_type(data_type)
    if isinstance(data_type, list) and data_type:
        return list_form.format(_describe(data_type[0], list_form, names))
    return names[_known_type(data_type)]


def _known_type(data_type: object) -> type:
    for known in INPUT_TYPES:
        # By identity: a nested schema has no hash, and some foreign types compare equal to the built-in ones.
        if data_type is known:
            return known
    raise ValueError(f'Unknown data type: {data_type}')


class KeyInfo:
    """
    A key of a schema: its name, whether it is required, its data type and the HTML input that fits it. The key is a
    name, alone or inside Optional.
    """

    def __init__(self, key: str | Optional, value: object) -> None:
        self._key = key
        self._value = value

    @property
    def key(self) -> str:
        key = self._key
        # Optional and Literal wrap the name, one inside the other too.
        while hasattr(key, 'schema'):
            key = key.schema
        return key

    @property
    def value(self) -> object:
        return self._value

    @property
    def required(self) -> bool:
        return not isinstance(self._key, Optional)

    @property
    def data_type(self) -> object:
        return extract_data_type(self.value)

    @property
    def is_float(self) -> bool:
        return self.data_type is float

    @property
    def data_type_str(self) -> str:
        return get_data_type_str(self.value)

    @property
    def input_type(self) -> str:
        if self.key == 'email':
            return 'email'
        return data_type_to_input_type(self.value)

    def __str__(self) -> str:
        desc = {
            'Key': self.key,
            'Required': self.required,
            'Data Type': self.data_type,
            'Data Type Str': self.data_type_str,
            'Input Type': self.input_type,
        }
        return 'KeyInfo(' + ', '.join(f'{name}: {value}' for name, value in desc.items()) + ')'


def get_schema_keys(schema: Schema) -> list[KeyInfo]:
    """
    Describes the keys of a schema.

    :param schema: The schema, of a dictionary.

    :return: A KeyInfo for each key.
    """
    return [KeyInfo(key, value) for key, value in schema.schema.items()]
