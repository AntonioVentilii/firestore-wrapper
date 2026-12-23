import json
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

from firestore_wrapper import FirestoreDB
from tests.support import patched_google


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

    def test_a_backup_that_stops_halfway_does_not_count(self):
        self.stream.side_effect = ConnectionError('lost')

        with self.assertRaises(ConnectionError):
            self.backups()
        self.assertEqual(list((self.folder / 'db_backup').iterdir()), [])

        self.stream.side_effect = None
        (backup,) = self.backups()
        self.assertEqual([path.name for path in backup.iterdir()], ['users.json'])

    def test_a_backup_that_cannot_be_moved_in_place_does_not_count(self):
        moving = mock.patch('firestore_wrapper.backup_manager.os.rename', side_effect=OSError('disk'))
        with moving as rename, self.assertRaises(OSError):
            self.backups()

        # Only within one disk is a rename a single step.
        self.assertTrue(rename.call_args[0][0].startswith(str(self.folder / 'db_backup')))

        self.assertEqual(list((self.folder / 'db_backup').iterdir()), [])

    def test_a_backup_is_named_after_its_start(self):
        with mock.patch('firestore_wrapper.backup_manager.datetime', wraps=datetime) as clock:
            clock.now.return_value = datetime(2026, 12, 23, 10, 30)

            def ten_minutes_later():
                clock.now.return_value = datetime(2026, 12, 23, 10, 40)
                return [self.document]

            self.stream.side_effect = ten_minutes_later
            (backup,) = self.backups()

        self.assertEqual(backup.name, '2026-12-23 103000')

    def test_two_backups_in_the_same_second_are_two_folders(self):
        with mock.patch('firestore_wrapper.backup_manager.datetime', wraps=datetime) as clock:
            clock.now.return_value = datetime(2026, 12, 23, 10, 30)
            db = FirestoreDB(credentials_path='key.json', collections=['users'], backup_folder=str(self.folder))
            db.save_collections_backup()

        backups = sorted((self.folder / 'db_backup').iterdir())
        self.assertEqual([backup.name for backup in backups], ['2026-12-23 103000', '2026-12-23 103001'])
        for backup in backups:
            self.assertEqual([path.name for path in backup.iterdir()], ['users.json'])


if __name__ == '__main__':
    unittest.main()
