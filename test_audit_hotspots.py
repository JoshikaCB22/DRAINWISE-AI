from pathlib import Path
import unittest

from audit_hotspots import audit, nearby


class HistoricalPoints(unittest.TestCase):
    def test_finite_line_distance_and_ties(self):
        edge = [((0, 0), (10, 0))]
        hits = nearby((5, 2), [('b', edge, None, None), ('a', edge, True, 'Main')], 2)
        self.assertEqual(hits['nearest_candidate'], 'a')
        self.assertEqual(hits['nearest_name'], 'Main')
        self.assertEqual(hits['segments'], 2)
        self.assertEqual(hits['screenable'], 1)
        self.assertEqual(hits['review_at_60mm'], 1)
        self.assertNotIn('outcome', hits)

    def test_beyond_end_and_collapsed_lines(self):
        links = [('a', [((0, 0), (10, 0))], False, 'Road'),
                 ('b', [((15, 0), (15, 0))], True, 'Collapsed')]
        result = nearby((15, 0), links, 4)
        self.assertIsNone(result['nearest_candidate'])
        self.assertIsNone(result['distance_m'])
        self.assertEqual(result['segments'], 0)

    def test_invalid_radius(self):
        for value in (0, -1, float('nan'), float('inf')):
            with self.assertRaises(ValueError):
                audit(Path('.'), Path('.'), value)
