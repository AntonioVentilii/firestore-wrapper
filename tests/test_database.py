import unittest
from unittest import mock

from google.auth.credentials import AnonymousCredentials

from firestore_wrapper import FirestoreDB
from tests.support import KEY_FILE_READER


class KeyFile(AnonymousCredentials):
    project_id = 'of-the-key'


class TheDatabase(unittest.TestCase):
    def test_it_is_of_the_project_of_the_key_and_the_default_one_unless_another_is_asked(self):
        key_file = mock.patch(KEY_FILE_READER, return_value=KeyFile())
        for arguments, database in (({}, '(default)'), ({'database': 'orders'}, 'orders')):
            # The real client: what it makes of no database, and of the environment, depends on it.
            with self.subTest(**arguments), key_file, mock.patch.dict('os.environ', {'GOOGLE_CLOUD_PROJECT': 'other'}):
                db = FirestoreDB(credentials_path='key.json', **arguments)

                path = db.create_doc_ref('users', 'u1')._document_path
                self.assertEqual(path, f'projects/of-the-key/databases/{database}/documents/users/u1')


if __name__ == '__main__':
    unittest.main()
