import unittest
import numpy as np
from landcover import DX, measure, sample


class CoverTests(unittest.TestCase):
    def test_disk_and_water_edge(self):
        a = np.full((51,51), 50, dtype=np.uint8)
        a[25,27] = 80
        self.assertEqual(measure(a,25.5,25.5,20), ("Built-up",92.3,round(1.5*DX,1)))
        self.assertEqual(measure(a,27.5,25.5)[2],0)
        a[25,26] = 0
        self.assertEqual(measure(a,25.5,25.5),(None,None,None))

    def test_unknown_and_expanding_search(self):
        a = np.full((51,51),10,dtype=np.uint8)
        self.assertEqual(measure(a,25,25),("Tree cover",0,None))
        a[25,44] = 80
        self.assertEqual(measure(a,25.5,25.5)[2],round(18.5*DX,1))
        self.assertEqual(measure(a,12,25)[2],None)
        self.assertEqual(sample(0,0),(None,None,None))
        self.assertIsNotNone(sample(80.22,12.98)[0])
