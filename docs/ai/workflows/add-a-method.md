# Add a method or a parameter to a manager

The most common change in the history: a new method (`get_document_data` with subcollections), or a
new optional parameter carried across a manager's methods (`parent_ref`, `operator`).

1. **Look for it first.** [`reusability.md`](../reusability.md) lists every method; a query that
   `get_collection_data_by_field` already answers needs no new one.
2. **Pick the manager** that owns the concern ([`structure.md`](../structure.md#where-new-code-goes)).
   Never `core.py`.
3. **Write it the way its neighbours are written** ([`patterns.md`](../patterns.md)): `parent_ref`
   last and resolved by `_collection_ref` or `create_doc_ref`, a `validator` on writes that take
   data, `ValueError` for wrong arguments before any write, a reST docstring, snapshots or dicts as
   the name says. No boolean flag that switches behaviour: two methods instead.
4. **A new optional parameter on an existing method goes at the end** of the signature, after
   `parent_ref` too, with a default that keeps today's behaviour, so every caller and subclass keeps
   working. When it belongs on several methods (as `parent_ref` did), add it to all of them in the same
   pull request, and pass it on where one method calls another (`add_documents_batch` passes it to
   `get_document_names`).
5. **A constructor parameter** goes through every `__init__` from `FirestoreDB` to the class that uses
   it, by keyword
   ([`structure.md`](../structure.md#the-mixin-chain)).
6. **Test it** with `recorded_database` ([`testing.md`](../testing.md)), and import the package.
7. **Update the docs:** the method in [`reusability.md`](../reusability.md); the root `README.md` when
   users should know about it.
8. **The version does not change here.** The release is its own pull request
   ([`release.md`](./release.md)).
