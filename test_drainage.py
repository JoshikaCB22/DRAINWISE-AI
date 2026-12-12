import unittest

from drainage import analyse


def layer(edges):
    def point(n):
        return [80.22+n/100000, 12.98]
    return dict(features=[dict(id=str(i), geometry=dict(coordinates=[point(u), point(v)]),
                               properties=dict(kind="channel", area="Velachery",
                                               first_node=u, last_node=v))
                          for i, (u, v) in enumerate(edges)])


class Network(unittest.TestCase):
    def test_fork_and_island(self):
        result = analyse(layer([(1, 2), (2, 3), (2, 4), (5, 6)]), "Velachery")
        s = result["summary"]
        self.assertEqual((s["junctions"], s["components"], s["endpoints"]), (1, 2, 5))
        self.assertEqual(len(s["nearby_ends"]), 6)
        self.assertEqual([f["properties"]["separated_pairs"] for f in result["features"][:4]],
                         [3, 3, 3, 1])

    def test_cycle_and_parallel(self):
        for edges in [[(1, 2), (2, 3), (3, 1)], [(1, 2), (2, 1)], [(1, 1)]]:
            self.assertEqual(analyse(layer(edges), "Velachery")["summary"]["cut_links"], 0)

    def test_unknown_coverage(self):
        self.assertEqual(analyse(layer([]), "Pallikaranai")["summary"]["coverage"],
                         "no_mapped_channels")

    def test_inconsistent_location(self):
        data = layer([(1, 2), (2, 3)])
        data["features"][1]["geometry"]["coordinates"][0][0] += .01
        with self.assertRaises(ValueError):
            analyse(data, "Velachery")
