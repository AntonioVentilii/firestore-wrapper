import unittest
from decimal import Decimal
from unittest import mock

from tests.support import commits, recorded_database

# One more than fits in a batch: whatever is wrong with it shows after the first batch is ready.
LAST = {'n': 500}
STORED = {'users/u1': {'n': 0}, 'others/u2': {'n': 0}, 'users/u1/items/i1': {'n': 0}}


class AddDocumentsBatch(unittest.TestCase):
    def setUp(self):
        self.db, self.api = recorded_database(self, STORED)

    def paths(self) -> list:
        return [[path for path, _, _ in commit] for commit in commits(self.api)]

    def test_each_document_goes_under_its_own_name_across_batches(self):
        names = [f'n{n}' for n in range(501)]

        self.db.add_documents_batch('users', [{'n': n} for n in range(501)], names)

        first, second = commits(self.api)
        self.assertEqual([path for path, _, _ in first + second], [f'users/{name}' for name in names])
        self.assertEqual([fields['n'] for _, _, fields in first + second], list(range(501)))
        self.assertEqual(len(second), 1)

    def test_a_name_already_taken_is_left_alone_unless_overwrite(self):
        self.db.add_documents_batch('users', [{'n': 1}, {'n': 2}], ['u1', 'u2'])
        self.db.add_documents_batch('users', [{'n': 1}, {'n': 2}], ['u1', 'u2'], overwrite=True)

        self.assertEqual(self.paths(), [['users/u2'], ['users/u1', 'users/u2']])

    def test_with_every_name_taken_nothing_is_committed(self):
        self.db.add_documents_batch('users', [{'n': 1}], ['u1'])

        self.assertEqual(commits(self.api), [])

    def test_under_a_parent_both_the_names_and_the_documents_are_its_own(self):
        parent = self.db.db.document('users/u1')

        self.db.add_documents_batch('items', [{'n': 1}, {'n': 2}], ['i1', 'u1'], parent_ref=parent)

        self.assertEqual(self.paths(), [['users/u1/items/u1']])

    def test_without_names_firestore_ids_are_made_up(self):
        self.db.add_documents_batch('users', [{'n': 1}, {'n': 2}])

        ((one, two),) = self.paths()
        self.assertNotEqual(one, two)
        self.assertRegex(one, '^users/[A-Za-z0-9]{20}$')

    def test_whatever_is_wrong_raises_before_any_write(self):
        good = [*({'n': n} for n in range(500)), LAST]
        names = [f'n{n}' for n in range(501)]
        cases = {
            'the validator refuses the last': (good, names, {'validator': refuse_the_last}, ValueError),
            'a name with a slash': (good, [*names[:-1], 'a/b'], {}, ValueError),
            'a value Firestore cannot hold': ([*good[:-1], {'n': Decimal(1)}], names, {}, TypeError),
            'too few names': (good, names[:-1], {}, ValueError),
            'too many names': (good, [*names, 'one more'], {}, ValueError),
            'no name at all': (good, [], {}, ValueError),
            'the same name twice': (good, [*names[:-1], 'n0'], {'overwrite': True}, ValueError),
        }
        for case, (data, document_names, options, error) in cases.items():
            with self.subTest(case):
                with self.assertRaises(error):
                    self.db.add_documents_batch('users', data, document_names, **options)

                self.assertEqual(commits(self.api), [])

    def test_a_batch_that_fails_raises_and_stops_the_ones_after_it(self):
        written = self.api.commit.return_value
        self.api.commit.side_effect = [written, ConnectionError('lost'), written]

        with self.assertRaisesRegex(ConnectionError, 'lost'):
            self.db.add_documents_batch('users', [{'n': n} for n in range(1001)])

        self.assertEqual([len(commit) for commit in commits(self.api)], [500, 500])

    def test_only_the_names_given_are_read_and_only_when_they_matter(self):
        self.db.add_documents_batch('users', [{'n': 1}, {'n': 2}])
        self.db.add_documents_batch('users', [{'n': 1}], ['u1'], overwrite=True)
        self.api.batch_get_documents.assert_not_called()

        self.db.add_documents_batch('users', [{'n': 1}], ['u2'])

        (call,) = self.api.batch_get_documents.call_args_list
        self.assertEqual([name.split('/')[-1] for name in call[1]['request']['documents']], ['u2'])
        self.assertEqual(list(call[1]['request']['mask'].field_paths), [])
        self.api.run_query.assert_not_called()

    def test_a_name_with_slashes_is_a_document_further_down(self):
        self.db.add_documents_batch('users', [{'n': 1}, {'n': 2}], ['u1', 'a/b/u1'])

        self.assertEqual(self.paths(), [['users/a/b/u1']])

    def test_without_verbose_nothing_is_printed(self):
        with mock.patch('builtins.print') as shown:
            self.db.add_documents_batch('users', [{'n': 1}, {'n': 2}], ['u1', 'u2'])

        shown.assert_not_called()

    def test_a_name_is_looked_up_however_many_come_before_it(self):
        db, api = recorded_database(self, {'users/n500': {'n': 0}})

        db.add_documents_batch('users', [{'n': n} for n in range(501)], [f'n{n}' for n in range(501)])

        ((*written,),) = commits(api)
        self.assertEqual([path for path, _, _ in written], [f'users/n{n}' for n in range(500)])
        asked = [len(call[1]['request']['documents']) for call in api.batch_get_documents.call_args_list]
        self.assertEqual(asked, [500, 1])

    def test_verbose_says_what_was_skipped_and_written(self):
        with mock.patch('builtins.print') as shown:
            self.db.add_documents_batch('users', [{'n': 1}, {'n': 2}], ['u1', 'u2'], verbose=True)

        self.assertEqual(
            [call[0][0] for call in shown.call_args_list],
            ["Document with name 'u1' already exists. Skipping...", 'Batch 1 write successful.'],
        )


def refuse_the_last(data):
    if data == LAST:
        raise ValueError('refused')


if __name__ == '__main__':
    unittest.main()
