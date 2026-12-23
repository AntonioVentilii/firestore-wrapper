import unittest

from tests.support import commits, recorded_database


class AnEmptyName(unittest.TestCase):
    def setUp(self):
        self.db, self.api = recorded_database(self)

    def test_it_raises_and_nothing_reaches_firestore(self):
        calls = {
            'create_doc_ref': (),
            'get_document': (),
            'update_document': ({'n': 1},),
            'delete_document': (),
        }
        for method, arguments in calls.items():
            with self.subTest(method), self.assertRaises(ValueError):
                getattr(self.db, method)('users', '', *arguments)

        self.assertEqual(self.api.method_calls, [])

    def test_with_id_as_name_it_is_no_name(self):
        name = self.db.add_document('users', {'n': 1}, document_name='', id_as_name=True)

        self.assertEqual([path for ((path, _, _),) in commits(self.api)], [f'users/{name}'])
        self.assertEqual(len(name), 20)


if __name__ == '__main__':
    unittest.main()
