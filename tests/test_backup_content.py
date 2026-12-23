import json
import tempfile
import unittest
from pathlib import Path

from tests.support import recorded_database


class BackupContent(unittest.TestCase):
    def test_each_file_holds_the_documents_of_its_own_collection(self):
        db, _ = recorded_database(self, {'users/u1': {'name': 'Ada'}, 'orders/o1': {'total': 9}, 'logs/l1': {'n': 1}})
        with tempfile.TemporaryDirectory() as folder:
            db.backup_folder = folder

            db.save_collections_backup(['users', 'orders'])

            saved = {path.name: json.loads(path.read_text(encoding='utf-8')) for path in Path(folder).rglob('*.json')}
        self.assertEqual(saved, {'users.json': {'u1': {'name': 'Ada'}}, 'orders.json': {'o1': {'total': 9}}})


if __name__ == '__main__':
    unittest.main()
