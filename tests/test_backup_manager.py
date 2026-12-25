import json
import os
import stat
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

    @unittest.skipUnless(os.name == 'posix', 'Elsewhere the mode of a folder does not say who can open it')
    def test_only_the_user_who_makes_a_backup_can_open_it(self):
        self.addCleanup(os.umask, os.umask(0))

        (backup,) = self.backups()

        self.assertEqual(stat.S_IMODE(backup.stat().st_mode), 0o700)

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

    def test_a_backup_that_stops_halfway_does_not_count(self):
        self.stream.side_effect = ConnectionError('lost')

        with self.assertLogs('firestore_wrapper.backup_manager', 'ERROR') as logs:
            self.assertEqual(self.backups(), [])
        self.assertIn('ConnectionError: lost', logs.output[0])

        self.stream.side_effect = None
        (backup,) = self.backups()
        self.assertEqual([path.name for path in backup.iterdir()], ['users.json'])

    def test_a_backup_that_cannot_be_moved_in_place_does_not_count(self):
        moving = mock.patch('firestore_wrapper.backup_manager.os.rename', side_effect=OSError('disk'))
        with moving as rename, self.assertLogs('firestore_wrapper.backup_manager', 'ERROR'):
            self.assertEqual(self.backups(), [])

        # Only within one disk is a rename a single step.
        self.assertTrue(rename.call_args[0][0].startswith(str(self.folder / 'db_backup')))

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

    def test_a_value_with_no_json_form_raises_when_the_backup_is_asked_for(self):
        self.document.to_dict.return_value = {'odd': object()}
        db = FirestoreDB(credentials_path='key.json', collections=['users'])
        db.backup_folder = str(self.folder)

        for backup in (db.save_collections_backup, db.ensure_backup):
            with self.subTest(backup.__name__), self.assertRaisesRegex(TypeError, 'type object$'):
                backup()


if __name__ == '__main__':
    unittest.main()
