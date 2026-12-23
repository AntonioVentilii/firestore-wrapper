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
        document = mock.MagicMock(id='u1')
        document.to_dict.return_value = {'name': 'Ada'}
        _, client_class = patched_google(self)
        client_class.return_value.collection.return_value.stream.return_value = [document]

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

    def test_a_backup_is_logged_and_prints_nothing(self):
        with self.assertLogs('firestore_wrapper.backup_manager', 'INFO') as logs, mock.patch('builtins.print') as shown:
            self.backups()

            self.backups()

        self.assertIn('Backup completed at', logs.output[0])
        self.assertIn('No new backup needed', logs.output[1])
        shown.assert_not_called()

    def test_only_a_backup_asked_for_warns_that_there_is_no_folder(self):
        with mock.patch('firestore_wrapper.backup_manager.logger') as logger:
            db = FirestoreDB(credentials_path='key.json')
            logger.warning.assert_not_called()

            db.save_collections_backup()
            logger.warning.assert_called_once()


if __name__ == '__main__':
    unittest.main()
