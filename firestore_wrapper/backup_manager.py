from __future__ import annotations

import base64
import json
import os
import tempfile
from datetime import datetime, timedelta
from typing import Sequence

from google.cloud.firestore_v1 import DocumentReference, GeoPoint

from .collection_manager import CollectionManager

# Backups made by earlier versions are found by these two: changing one hides them.
BACKUPS_FOLDER = 'db_backup'
BACKUP_NAME_FORMAT = '%Y-%m-%d %H%M%S'


def _to_json(value: object) -> object:
    """
    The JSON form of the Firestore values json does not know.
    """
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, DocumentReference):
        return value.path
    if isinstance(value, GeoPoint):
        return {'latitude': value.latitude, 'longitude': value.longitude}
    if isinstance(value, bytes):
        return base64.b64encode(value).decode('ascii')
    # A vector, which is a Sequence: its class is missing from the oldest google-cloud-firestore the library accepts.
    if isinstance(value, Sequence):
        return list(value)
    raise TypeError(f'A backup cannot hold a value of type {type(value).__name__}')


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

        # Named after its start: what is written meanwhile may not be in it.
        started = datetime.now()
        backups_path = os.path.join(self.backup_folder, BACKUPS_FOLDER)
        os.makedirs(backups_path, exist_ok=True)

        # Written aside and moved in one step: a backup that stops halfway must not pass for a recent one.
        with tempfile.TemporaryDirectory(dir=backups_path) as aside:
            unfinished_path = os.path.join(aside, 'backup')
            os.mkdir(unfinished_path)
            for collection_name in collection_names:
                with open(os.path.join(unfinished_path, f'{collection_name}.json'), 'w', encoding='utf-8') as f:
                    json.dump(
                        self.get_collection_data_as_dict(collection_name),
                        f,
                        ensure_ascii=False,
                        indent=4,
                        default=_to_json,
                    )
            backup_path = _publish(unfinished_path, backups_path, started)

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


def _publish(unfinished_path: str, backups_path: str, moment: datetime) -> str:
    # The name holds no more than the second, and another backup, of another process too, can have the same one.
    while True:
        backup_path = os.path.join(backups_path, moment.strftime(BACKUP_NAME_FORMAT))
        try:
            os.rename(unfinished_path, backup_path)
        except OSError:
            if not os.path.isdir(backup_path):
                raise
            moment += timedelta(seconds=1)
        else:
            return backup_path
