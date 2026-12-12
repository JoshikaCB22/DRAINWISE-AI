import unittest
from pilot import convert, query, WINDOWS


def way(k, nodes, tag):
    return dict(id=k, type="way", nodes=nodes, tags={tag:"test"},
                geometry=[dict(lon=80.22+i/1000,lat=12.98) for i in nodes])


class GIS(unittest.TestCase):
    def test_junction(self):
        raw = dict(elements=[way(1,[1,2,3,4],"highway"),way(2,[3,5],"waterway")])
        a,b,c = convert(raw,"Velachery")["features"]
        self.assertEqual(len(a["geometry"]["coordinates"]),3)
        self.assertEqual(b["properties"]["first_node"],3)
        self.assertEqual(c["properties"]["kind"],"channel")
        self.assertEqual(c["properties"]["evidence"],"mapped")

    def test_bad_data(self):
        w = way(1,[1,2],"highway")
        w["geometry"][0]["lat"] = 80
        for raw in [{},dict(elements=[w]),dict(elements=[way(2,[1,1],"highway")]),
                    dict(remark="timeout",elements=[w])]:
            with self.assertRaises(ValueError):
                convert(raw,"Velachery")

    def test_windows(self):
        self.assertEqual(len({query(a) for a in WINDOWS}),3)
