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
        self.past_backup(days=7)

        self.assertEqual(len(self.backups()), 2)

    def test_a_backup_is_logged_and_prints_nothing(self):
        with self.assertLogs('firestore_wrapper.backup_manager', 'INFO') as logs, mock.patch('builtins.print') as shown:
            self.backups()

            self.backups()

        self.assertIn(f'Backup completed at {self.folder}', logs.output[0])
        self.assertIn('No new backup needed', logs.output[1])
        shown.assert_not_called()

    def test_only_a_backup_asked_for_warns_that_there_is_no_folder(self):
        with mock.patch('firestore_wrapper.backup_manager.logger') as logger:
            db = FirestoreDB(credentials_path='key.json')
            logger.warning.assert_not_called()

            db.save_collections_backup()
            logger.warning.assert_called_once()

    def test_the_latest_backup_is_the_one_that_counts(self):
        for days in (30, 2, 20):
            self.past_backup(days=days)

        self.assertEqual(len(self.backups()), 3)

    def test_a_backup_is_text_people_can_read(self):
        self.document.to_dict.return_value = {'name': 'Zo\u00eb'}

        (backup,) = self.backups()

        self.assertIn('Zo\u00eb', (backup / 'users.json').read_text(encoding='utf-8'))

    def test_max_days_moves_the_limit(self):
        self.past_backup(days=2)
        db = FirestoreDB(credentials_path='key.json', collections=['users'], backup_folder=str(self.folder))

        db.ensure_backup(max_days=3)
        self.assertEqual(len(list((self.folder / 'db_backup').iterdir())), 1)

        db.ensure_backup(max_days=1)
        self.assertEqual(len(list((self.folder / 'db_backup').iterdir())), 2)

    def test_whatever_else_is_in_the_folder_is_not_a_backup(self):
        (self.folder / 'db_backup' / 'notes').mkdir(parents=True)
        (self.folder / 'db_backup' / datetime.now().strftime('%Y-%m-%d 000000')).write_text('a file, not a backup')

        self.assertEqual(len(self.backups()), 3)

    def test_the_folder_can_start_from_the_home_and_change(self):
        db = FirestoreDB(credentials_path='key.json')
        self.assertIsNone(db.backup_folder)

        with mock.patch.dict('os.environ', {'HOME': '/home/ada', 'USERPROFILE': '/home/ada'}):
            db.backup_folder = '~/copies'
            self.assertEqual(db.backup_folder, '/home/ada/copies')

    def test_the_collections_are_the_ones_asked_then_the_objects_then_all(self):
        self.client.collections.return_value = [mock.MagicMock(id=name) for name in ('users', 'orders', 'logs')]
        for own, asked, saved in (
            (['users'], ['orders'], ['orders.json']),
            (['users'], None, ['users.json']),
            (None, None, ['logs.json', 'orders.json', 'users.json']),
        ):
            with self.subTest(own=own, asked=asked), tempfile.TemporaryDirectory() as folder:
                db = FirestoreDB(credentials_path='key.json', collections=own)
                db.backup_folder = folder

                db.save_collections_backup(asked)

                (backup,) = (Path(folder) / 'db_backup').iterdir()
                self.assertEqual(sorted(path.name for path in backup.iterdir()), saved)


if __name__ == '__main__':
    unittest.main()
