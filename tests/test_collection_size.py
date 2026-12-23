import unittest
from unittest import mock

from google.auth.credentials import AnonymousCredentials
from google.cloud.firestore import Client
from google.cloud.firestore_v1.types import AggregationResult, RunAggregationQueryResponse, Value

from tests.support import database


class CollectionSize(unittest.TestCase):
    def test_firestore_counts_and_no_document_is_read(self):
        db, _ = database(self)
        # The real client: only its network API is a mock.
        db.db = Client(project='p', credentials=AnonymousCredentials())
        api = db.db._firestore_api_internal = mock.MagicMock()
        counted = AggregationResult(aggregate_fields={'all': Value(integer_value=1234)})
        api.run_aggregation_query.return_value = iter([RunAggregationQueryResponse(result=counted)])

        self.assertEqual(db.get_collection_size('users'), 1234)
        api.run_query.assert_not_called()


if __name__ == '__main__':
    unittest.main()
