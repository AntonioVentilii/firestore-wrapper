import json
import tempfile
import unittest
from pathlib import Path

from tests.support import recorded_database


class BackupContent(unittest.TestCase):
    def saved(self, stored, collections=None) -> dict:
        """The files of a backup of these documents, each by its path inside the backup."""
        db, _ = recorded_database(self, stored)
        with tempfile.TemporaryDirectory() as folder:
            db.backup_folder = folder

            db.save_collections_backup(collections)

            (backup,) = (Path(folder) / 'db_backup').iterdir()
            return {
                path.relative_to(backup).as_posix(): json.loads(path.read_text(encoding='utf-8'))
                for path in backup.rglob('*.json')
            }

    def test_each_file_holds_the_documents_of_its_own_collection(self):
        saved = self.saved({'users/u1': {'name': 'Ada'}, 'orders/o1': {'total': 9}, 'logs/l1': {'n': 1}},
                           ['users', 'orders'])

        self.assertEqual(saved, {'users.json': {'u1': {'name': 'Ada'}}, 'orders.json': {'o1': {'total': 9}}})

    def test_the_subcollections_go_by_path_in_a_file_of_their_own(self):
        saved = self.saved({
            'users/u1': {'name': 'Ada'},
            'users/u1/items/i1': {'n': 1},
            'users/u1/items/i1/parts/p1': {'n': 2},
            'orders/o1': {'total': 9},
        })

        self.assertEqual(saved, {
            'users.json': {'u1': {'name': 'Ada'}},
            'subcollections/users.json': {
                'users/u1/items': {'i1': {'n': 1}},
                'users/u1/items/i1/parts': {'p1': {'n': 2}},
            },
            'orders.json': {'o1': {'total': 9}},
        })

    def test_a_subcollection_of_a_document_that_does_not_exist_is_saved(self):
        saved = self.saved({'users/gone/items/i1': {'n': 1}}, ['users'])

        self.assertEqual(saved, {
            'users.json': {},
            'subcollections/users.json': {'users/gone/items': {'i1': {'n': 1}}},
        })


if __name__ == '__main__':
    unittest.main()
