import tempfile
import unittest
from pathlib import Path
from swes import tools

class SessionDatabaseTests(unittest.TestCase):
    def test_sessions_are_isolated(self):
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/"a.sqlite3",Path(d)/"b.sqlite3"
            with tools.use_database(a):
                tools.save_client(name="Only A")
                with tools.use_database(b):
                    self.assertEqual(tools.clients(),[])
                    tools.save_client(name="Only B")
                self.assertEqual([x["name"] for x in tools.clients()],["Only A"])
            with tools.use_database(b):
                self.assertEqual([x["name"] for x in tools.clients()],["Only B"])
