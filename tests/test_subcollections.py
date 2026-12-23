import unittest
from unittest import mock

from tests.support import database


def snapshot(name, data, **subcollections) -> mock.MagicMock:
    document = mock.MagicMock(id=name)
    document.to_dict.return_value = data
    document.reference.collections.return_value = [
        mock.MagicMock(id=key, stream=mock.Mock(return_value=documents)) for key, documents in subcollections.items()
    ]
    return document


class WithSubcollections(unittest.TestCase):
    def setUp(self):
        self.db, client = database(self)
        self.line = snapshot('l1', {'item': 'oil'}, notes=[snapshot('n1', {'text': 'fragile'})])
        self.get = client.collection.return_value.document.return_value.get
        self.get.return_value = snapshot('o1', {'total': 9}, lines=[self.line])

    def test_the_documents_below_come_under_their_collections_at_every_level(self):
        data = self.db.get_document_data('orders', 'o1', with_subcollections=True)

        notes = {'n1': {'text': 'fragile'}}
        self.assertEqual(data, {'total': 9, 'lines': {'l1': {'item': 'oil', 'notes': notes}}})

    def test_with_id_reaches_every_level(self):
        data = self.db.get_document_data('orders', 'o1', with_id=True, with_subcollections=True)

        self.assertEqual(data['id'], 'o1')
        self.assertEqual(data['lines']['l1']['notes']['n1'], {'text': 'fragile', 'id': 'n1'})

    def test_a_document_below_is_read_once_with_its_collection(self):
        self.db.get_document_data('orders', 'o1', with_subcollections=True)

        self.get.assert_called_once_with()
        self.line.reference.get.assert_not_called()


if __name__ == '__main__':
    unittest.main()
