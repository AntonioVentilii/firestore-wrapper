from __future__ import annotations

from .backup_manager import BackupManager
from .document_manager import DocumentManager
from .query_manager import QueryManager
from .utility_manager import UtilityManager


class FirestoreDB(BackupManager, DocumentManager, QueryManager, UtilityManager):
    """
    The whole library in one class: collections, documents, queries, migrations and backups. It is built with the
    parameters of BackupManager.
    """
