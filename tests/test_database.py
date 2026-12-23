import unittest
from unittest import mock

from google.auth.credentials import AnonymousCredentials

from firestore_wrapper import FirestoreDB


class TheDatabase(unittest.TestCase):
    def test_it_is_the_default_one_unless_another_is_asked(self):
        key_file = mock.patch(
            'firestore_wrapper.firestore_base.service_account.Credentials.from_service_account_file',
            return_value=AnonymousCredentials(),
        )
        for arguments, database in (({}, '(default)'), ({'database': 'orders'}, 'orders')):
            # The real client: what it makes of no database depends on its version.
            with self.subTest(**arguments), key_file, mock.patch.dict('os.environ', {'GOOGLE_CLOUD_PROJECT': 'p'}):
                db = FirestoreDB(credentials_path='key.json', **arguments)

                path = db.create_doc_ref('users', 'u1')._document_path
                self.assertEqual(path, f'projects/p/databases/{database}/documents/users/u1')


if __name__ == '__main__':
    unittest.main()
