import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

from google.cloud.firestore_v1 import DocumentReference, GeoPoint

from firestore_wrapper import FirestoreDB
from tests.support import patched_google


try:
    from google.cloud.firestore_v1.vector import Vector
except ImportError:  # The oldest google-cloud-firestore the library accepts has no vectors.
    from collections import UserList as Vector


class BackupOnConstruction(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.document = mock.MagicMock(id='u1')
        self.document.to_dict.return_value = {'name': 'Ada'}
        _, client_class = patched_google(self)
        self.client = client_class.return_value
        self.stream = self.client.collection.return_value.stream
        self.stream.return_value = [self.document]

    def backups(self) -> list:
        """The backups on disk after building a FirestoreDB on the folder."""
        FirestoreDB(credentials_path='key.json', collections=['users'], backup_folder=str(self.folder))
        return sorted((self.folder / 'db_backup').iterdir())

    def past_backup(self, days: int):
        # Spelled out on purpose: backups made by earlier versions carry this folder and this format.
        name = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d %H%M%S')
        (self.folder / 'db_backup' / name).mkdir(parents=True)

    def test_the_first_backup_holds_each_collection_as_json(self):
        (backup,) = self.backups()

        self.assertEqual(json.loads((backup / 'users.json').read_text(encoding='utf-8')), {'u1': {'name': 'Ada'}})

    def test_a_recent_backup_is_enough(self):
        self.past_backup(days=2)

        self.assertEqual(len(self.backups()), 1)

    def test_an_old_backup_gets_a_new_one(self):
        self.past_backup(days=8)

        self.assertEqual(len(self.backups()), 2)

    def test_every_firestore_value_is_saved(self):
        self.document.to_dict.return_value = {
            'at': datetime(2026, 12, 23, 10, 30, tzinfo=timezone.utc),
            'owner': DocumentReference('users', 'u2', client=mock.MagicMock()),
            'place': GeoPoint(43.7, 11.2),
            'photo': b'\x00\xff',
            'embedding': Vector([0.5, 1.0]),
            'nested': [{'at': datetime(2026, 1, 1)}],
        }

        (backup,) = self.backups()

        self.assertEqual(
            json.loads((backup / 'users.json').read_text(encoding='utf-8'))['u1'],
            {
                'at': '2026-12-23T10:30:00+00:00',
                'owner': 'users/u2',
                'place': {'latitude': 43.7, 'longitude': 11.2},
                'photo': 'AP8=',
                'embedding': [0.5, 1.0],
                'nested': [{'at': '2026-01-01T00:00:00'}],
            },
        )

    def test_a_value_with_no_json_form_raises(self):
        self.document.to_dict.return_value = {'odd': object()}

        with self.assertRaisesRegex(TypeError, 'type object$'):
            self.backups()


if __name__ == '__main__':
    unittest.main()
