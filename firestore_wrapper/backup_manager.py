from __future__ import annotations

import base64
import contextlib
import json
import logging
import os
import tempfile
from datetime import datetime, timedelta
from typing import Sequence

from google.cloud.firestore_v1 import DocumentReference, GeoPoint

from .collection_manager import CollectionManager

# Backups made by earlier versions are found by these two: changing one hides them.
BACKUPS_FOLDER = 'db_backup'
BACKUP_NAME_FORMAT = '%Y-%m-%d %H%M%S'

logger = logging.getLogger(__name__)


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

    def __init__(self, credentials_path: str, database: str | None = None, collections: list[str] | None = None,
                 backup_folder: str | None = None):
        """
        Initializes the BackupManager instance and, with a backup folder, takes a backup if the latest one is too old. A
        backup that fails is logged as an error and does not stop the object from being built.

        :param credentials_path: Path to the Google Cloud service account credentials JSON file.
        :param database: Optional ID of the Firestore database to use instead of the default one.
        :param collections: Optional list of collection names. When given, the backups hold only these.
        :param backup_folder: Optional path to a folder where backups will be stored.
        """
        super().__init__(credentials_path=credentials_path, database=database, collections=collections)
        self._backup_folder = backup_folder
        self.collections_to_backup = collections
        try:
            self.ensure_backup()
        except Exception:
            # An app must start without its backup too: the next object built on the folder tries again.
            logger.exception('The backup failed')

    @property
    def backup_folder(self) -> str | None:
        return os.path.expanduser(self._backup_folder) if self._backup_folder else None

    @backup_folder.setter
    def backup_folder(self, value: str | None) -> None:
        self._backup_folder = value

    def save_collections_backup(self, collections: list[str] | None = None) -> None:
        """
        Saves a backup in the backup folder, one JSON file per collection. Without a backup folder it does nothing but
        say so.

        :param collections: Optional list of collection names to back up. If None or empty, the ones given to the
            constructor, or every collection of the database.
        """
        if not self.backup_folder:
            logger.warning('No backup: this object has no backup_folder.')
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

        logger.info('Backup completed at %s', backup_path)

    def ensure_backup(self, max_days: int = 7) -> None:
        """
        Ensures that a backup is taken if the latest backup is older than the specified number of days. If no backup
        exists, or the latest backup is too old, a new backup is created. Without a backup folder it does nothing.

        Every backup in the folder counts, one of only some collections too: after save_collections_backup(['users'])
        no other collection is saved until that backup is too old. Objects with other collections, or on another
        database, need a folder of their own.

        :param max_days: The maximum number of days that can elapse before a new backup is required.
        """
        if not self.backup_folder:
            return

        latest_backup = _latest_backup(os.path.join(self.backup_folder, BACKUPS_FOLDER))
        if latest_backup and datetime.now() - latest_backup <= timedelta(days=max_days):
            logger.info('No new backup needed: the latest is of %s', latest_backup)
            return
        self.save_collections_backup()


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
