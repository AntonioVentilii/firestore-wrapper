from schema import And, Optional, Schema, SchemaError

# The types a schema key can have, each with its HTML input type.
INPUT_TYPES = {str: 'text', int: 'number', float: 'number', bool: 'checkbox'}


def validate_data(data: dict, data_schema: Schema):
    try:
        data_schema.validate(data)
        print("Data is valid.")
    except SchemaError as e:
        print("Data is invalid:", str(e))


def extract_data_type(data_type) -> type:
    if isinstance(data_type, And):
        return data_type.args[0]  # type: ignore[return-value]
    else:
        return data_type


def get_data_type_str(data_type) -> str:
    data_type = extract_data_type(data_type)
    if isinstance(data_type, list) and data_type:
        return f'list[{get_data_type_str(data_type[0])}]'
    return _known_type(data_type).__name__


def data_type_to_input_type(data_type) -> str:
    data_type = extract_data_type(data_type)
    if isinstance(data_type, list) and data_type:
        return f'list_{data_type_to_input_type(data_type[0])}'
    return INPUT_TYPES[_known_type(data_type)]


def _known_type(data_type) -> type:
    for known in INPUT_TYPES:
        # By identity: a nested schema has no hash, and some foreign types compare equal to the built-in ones.
        if data_type is known:
            return known
    raise ValueError(f'Unknown data type: {data_type}')


class KeyInfo:

    def __init__(self, key: str, value):
        self._key = key
        self._value = value

    @property
    def key(self):
        key = self._key
        # Optional and Literal wrap the name, one inside the other too.
        while hasattr(key, 'schema'):
            key = key.schema
        return key

    @property
    def value(self):
        return self._value

    @property
    def required(self):
        return not isinstance(self._key, Optional)

    @property
    def data_type(self):
        return extract_data_type(self.value)

    @property
    def is_float(self):
        return self.data_type is float

    @property
    def data_type_str(self):
        return get_data_type_str(self.data_type)

    @property
    def input_type(self):
        if self.key == 'email':
            return 'email'
        else:
            return data_type_to_input_type(self.data_type)

    def __str__(self):
        desc = {
            'Key': self.key,
            'Required': self.required,
            'Data Type': self.data_type,
            'Data Type Str': self.data_type_str,
            'Input Type': self.input_type,
        }
        text = ', '.join([f'{k}: {v}' for k, v in desc.items()])
        return f'KeyInfo({text})'


def get_schema_keys(schema: Schema) -> list[KeyInfo]:
    keys_info = []
    for key, value in schema.schema.items():
        keys_info.append(KeyInfo(key, value))
    return keys_info
