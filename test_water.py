import unittest
from importlib.util import find_spec


@unittest.skipUnless(find_spec("rasterio"), "Optional WorldCover dependencies required")
class Water(unittest.TestCase):
    def test_pixel_centres_and_nodata(self):
        import numpy as np
        from water import aggregate
        values = np.array([[80,80,50,50,50,50,80,0],
                           [50,50,80,50,50,50,50,50]])
        x = np.arange(8)+.5
        y = np.array([1.5,.5])
        result = aggregate(values,x,y,[0,0,8,2],(1,4))
        self.assertEqual(result.tolist(),[[2,1,0,3]])
        self.assertEqual(aggregate(values,x,y,[0,0,8,2],(2,1)).tolist(),[[3],[1]])
