import sqlite3
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from audit_pilot import audit
from features import SCHEMA
from ml import FIELDS


class Audit(unittest.TestCase):
    def test_read_only_and_missing_labels(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            path = folder/"features.sqlite"
            with self.assertRaises(sqlite3.OperationalError):
                audit(folder)
            self.assertFalse(path.exists())
            with closing(sqlite3.connect(path)) as db:
                db.executescript(SCHEMA+"""
                INSERT INTO streets(id,snapshot,area,relative_m,channel_distance_m,channels_missing,edge_window)
                VALUES ('1','v','A',-2,251,0,0),('2','v','A',-3,290,0,1),('3','v','B',-4,NULL,1,0);
                """)
            before = path.read_bytes()
            result = audit(folder)
            self.assertFalse(result['split']['ready'])
            a,b = result['areas']
            self.assertEqual((a['screenable'],a['review_at_60mm']),(1,1))
            self.assertIsNone(b['review_at_60mm'])
            (folder/'verified.csv').write_text(','.join(FIELDS)+'\n')
            self.assertIn("No reviewed",audit(folder)['split']['reason'])
            self.assertEqual(path.read_bytes(),before)
