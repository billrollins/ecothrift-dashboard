"""Shared test helpers."""
from django.db import connections
from django.test import TransactionTestCase


class SeedKeepingTransactionTestCase(TransactionTestCase):
    """A ``TransactionTestCase`` that leaves the rows our data migrations seeded in place.

    Django empties every table after each test of a ``TransactionTestCase``. The test gate keeps its
    test databases between runs (``--reuse-db``), so the seeded rows (routines, groups, marketplaces
    and the rest) stayed gone, and later runs that landed on that database failed for no reason of
    their own. Here the rows are put back before each test and once more after the last one.
    """

    serialized_rollback = True

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        for alias in cls._databases_names(include_mirrors=False):
            contents = getattr(connections[alias], '_test_serialized_contents', None)
            if contents:
                connections[alias].creation.deserialize_db_from_string(contents)
