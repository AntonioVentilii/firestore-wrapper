import unittest
from unittest import mock

from tests.support import database

# Each call as (method, arguments after the collection name, what it calls on the collection or on its document).
ON_THE_COLLECTION = [
    ('get_collection', (), 'get'),
    ('get_collection_size', (), 'get'),
    ('get_collection_data', (), 'stream'),
    ('get_collection_data_as_dict', (), 'stream'),
    ('get_document_names', (), 'stream'),
    ('delete_collection', (), 'stream'),
    ('get_collection_data_by_field', ('age', 3), 'where'),
    ('add_data', ({'n': 1},), 'add'),
]
ON_A_DOCUMENT = [
    ('get_document', ('i1',), 'get'),
    ('get_document_data', ('i1',), 'get'),
    ('delete_document', ('i1',), 'delete'),
    ('update_document', ('i1', {'n': 1}), 'update'),
    ('add_document', ({'n': 1}, 'i1'), 'set'),
]


class ParentRef(unittest.TestCase):
    def setUp(self):
        self.db, self.client = database(self)
        self.parent = mock.MagicMock()

    def check(self, method, args, reached):
        for holder, other, kwargs in (
            (self.client, self.parent, {}),
            (self.parent, self.client, {'parent_ref': self.parent}),
        ):
            with self.subTest(method=method, **kwargs):
                holder.reset_mock()
                other.reset_mock()

                getattr(self.db, method)('items', *args, **kwargs)

                holder.collection.assert_called_once_with('items')
                reached(holder).assert_called_once()
                other.collection.assert_not_called()

    def test_a_call_on_a_collection_goes_to_the_parent_or_to_the_database(self):
        for method, args, name in ON_THE_COLLECTION:
            self.check(method, args, lambda holder, name=name: getattr(holder.collection.return_value, name))

    def test_the_names_of_the_collections_are_of_the_parent_or_of_the_database(self):
        self.client.collections.return_value = [mock.MagicMock(id='users')]
        self.parent.collections.return_value = [mock.MagicMock(id='items')]

        self.assertEqual(self.db.get_collection_names(), ['users'])
        self.assertEqual(self.db.get_collection_names(parent_ref=self.parent), ['items'])

    def test_a_call_on_a_document_goes_to_the_parent_or_to_the_database(self):
        for method, args, name in ON_A_DOCUMENT:
            self.check(
                method,
                args,
                lambda holder, name=name: getattr(holder.collection.return_value.document.return_value, name),
            )


if __name__ == '__main__':
    unittest.main()
