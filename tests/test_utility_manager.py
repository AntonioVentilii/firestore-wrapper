import unittest

from tests.support import commits, recorded_database


class ChangeFieldName(unittest.TestCase):
    def rename(self, data, old, new) -> list:
        db, api = recorded_database(self, {'users/u1': data, 'users/u2': data, 'others/u1': data})
        db.change_field_name('users', 'u1', old, new)
        return commits(api)

    def test_the_value_moves_to_the_new_name_and_the_old_field_goes(self):
        # A field in the mask and not among the fields is deleted.
        self.assertEqual(
            self.rename({'mail': 'a@b.c', 'age': 3}, 'mail', 'email'),
            [[('users/u1', ['email', 'mail'], {'email': 'a@b.c'})]],
        )

    def test_a_field_renamed_to_its_own_name_stays(self):
        self.assertEqual(self.rename({'mail': 'a@b.c'}, 'mail', 'mail'), [[('users/u1', ['mail'], {'mail': 'a@b.c'})]])

    def test_a_dot_is_part_of_the_name(self):
        self.assertEqual(
            self.rename({'a.b': 1, 'a': {'b': 2}}, 'a.b', 'first-name'),
            [[('users/u1', ['`a.b`', '`first-name`'], {'first-name': 1})]],
        )

    def test_a_missing_field_or_document_raises_and_writes_nothing(self):
        for name in ('u1', 'nobody'):
            with self.subTest(name=name):
                db, api = recorded_database(self, {'users/u1': {'age': 3}})

                with self.assertRaises(KeyError):
                    db.change_field_name('users', name, 'mail', 'email')

                self.assertEqual(commits(api), [])


if __name__ == '__main__':
    unittest.main()
