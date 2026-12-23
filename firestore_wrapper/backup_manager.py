from __future__ import annotations

import contextlib
import json
import os
from datetime import datetime, timedelta

from .collection_manager import CollectionManager

# Backups made by earlier versions are found by these two: changing one hides them.
BACKUPS_FOLDER = 'db_backup'
BACKUP_NAME_FORMAT = '%Y-%m-%d %H%M%S'


class BackupManager(CollectionManager):

    def __init__(self, credentials_path: str, database: str = None, collections: list[str] = None,
                 backup_folder: str = None):
        """
        Initializes the FirestoreDB instance.

        :param credentials_path: Path to the Google Cloud service account credentials JSON file.
        :param database: Optional database URL. If provided, this database is used instead of the default.
        :param collections: Optional list of collection names to initialize.
        :param backup_folder: Optional path to a folder where backups will be stored.
        """
        super().__init__(credentials_path=credentials_path, database=database, collections=collections)
        self._backup_folder = backup_folder
        self.collections_to_backup = collections
        self.ensure_backup()

    @property
    def backup_folder(self) -> str | None:
        return os.path.expanduser(self._backup_folder) if self._backup_folder else None

    @backup_folder.setter
    def backup_folder(self, value: str):
        self._backup_folder = value

    def save_collections_backup(self, collections: list[str] = None):
        """
        Saves a backup of specified collections or all collections if none are specified. The backup is saved in the
        backup folder specified during the initialization of the FirestoreDB instance.

        :param collections: Optional list of collection names to back up. If None, back up all collections.
        """
        if not self.backup_folder:
            print('Property backup_folder must be provided to save backup. Nothing will be done.')
            return
        collection_names = collections or self.collections_to_backup or self.get_collection_names()

        backup_path = os.path.join(self.backup_folder, BACKUPS_FOLDER, datetime.now().strftime(BACKUP_NAME_FORMAT))
        os.makedirs(backup_path, exist_ok=True)

        for collection_name in collection_names:
            collection_data = self.get_collection_data_as_dict(collection_name)
            file_path = os.path.join(backup_path, f"{collection_name}.json")
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(collection_data, f, ensure_ascii=False, indent=4)

        print(f"Backup completed at {backup_path}")

    def ensure_backup(self, max_days: int = 7):
        """
        Ensures that a backup is taken if the latest backup is older than the specified number of days. If no backup
        exists, or the latest backup is too old, a new backup is created.

        :param max_days: The maximum number of days that can elapse before a new backup is required.
        """
        if not self.backup_folder:
            print('Property backup_folder must be provided to save backup. Nothing will be done.')
            return

        latest_backup = self._latest_backup(os.path.join(self.backup_folder, BACKUPS_FOLDER))
        if latest_backup and datetime.now() - latest_backup <= timedelta(days=max_days):
            print('A recent DB backup already exists. No new backup needed.')
            print(f'Latest DB backup: {latest_backup}')
            return
        self.save_collections_backup()

    @staticmethod
    def _latest_backup(backups_path: str) -> datetime | None:
        if not os.path.isdir(backups_path):
            return None
        dates = []
        for entry in os.scandir(backups_path):
            # Whatever else is in the folder is not a backup.
            with contextlib.suppress(ValueError):
                if entry.is_dir():
                    dates.append(datetime.strptime(entry.name, BACKUP_NAME_FORMAT))
        return max(dates, default=None)
