import unittest

from tests.support import database, snapshot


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

    def test_a_field_with_the_name_of_a_subcollection_gives_way(self):
        self.get.return_value = snapshot('o1', {'lines': 'a field'}, lines=[self.line])

        data = self.db.get_document_data('orders', 'o1', with_subcollections=True)

        self.assertEqual(list(data['lines']), ['l1'])

    def test_a_document_below_is_read_once_with_its_collection(self):
        self.db.get_document_data('orders', 'o1', with_subcollections=True)

        self.get.assert_called_once_with()
        self.line.reference.get.assert_not_called()


if __name__ == '__main__':
    unittest.main()
