from __future__ import annotations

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
        Initializes the BackupManager instance and, with a backup folder, takes a backup if the latest one is too old.

        :param credentials_path: Path to the Google Cloud service account credentials JSON file.
        :param database: Optional ID of the Firestore database to use instead of the default one.
        :param collections: Optional list of collection names. When given, the backups hold only these.
        :param backup_folder: Optional path to a folder where backups will be stored.
        """
        super().__init__(credentials_path=credentials_path, database=database, collections=collections)
        self._backup_folder = backup_folder
        self.collections_to_backup = collections
        self.ensure_backup()

    @property
    def backup_folder(self) -> str:
        v = self._backup_folder
        if v is not None and '~' in v:
            v = os.path.expanduser(v)
        return v  # type: ignore[return-value]

    @backup_folder.setter
    def backup_folder(self, value: str):
        self._backup_folder = value

    def save_collections_backup(self, collections: list[str] = None):
        """
        Saves a backup in the backup folder, one JSON file per collection. Without a backup folder it does nothing but
        say so.

        :param collections: Optional list of collection names to back up. If None or empty, the ones given to the
            constructor, or every collection of the database.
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

        backup_base_path = os.path.join(self.backup_folder, BACKUPS_FOLDER)

        if not os.path.exists(backup_base_path):
            self.save_collections_backup()
            return

        backup_dirs = [d for d in os.listdir(backup_base_path) if os.path.isdir(os.path.join(backup_base_path, d))]
        backup_dates = []
        for dir_name in backup_dirs:
            try:
                backup_date = datetime.strptime(dir_name, BACKUP_NAME_FORMAT)
                backup_dates.append(backup_date)
            except ValueError:
                continue

        if backup_dates:
            latest_backup_date = max(backup_dates)
            if datetime.now() - latest_backup_date > timedelta(days=max_days):
                self.save_collections_backup()
            else:
                print("A recent DB backup already exists. No new backup needed.")
                print(f"Latest DB backup: {latest_backup_date}")
        else:
            self.save_collections_backup()
