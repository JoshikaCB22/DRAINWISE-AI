import unittest
from importlib.util import find_spec


@unittest.skipUnless(find_spec('rasterio'), 'Optional radar dependencies required')
class Change(unittest.TestCase):
    def test_directions_and_mask(self):
        import numpy as np
        from radar_change import compare
        data = np.ones((2,2,5,25))
        data[1,:,0,0] = np.nan
        data[1,0,:,10:15] = 4
        data[1,:,:,15:20] = .25
        data[1,:,:,20:] = 4
        codes, delta = compare(data)
        self.assertEqual(codes.tolist(),[[0,1,2,3,4]])
        self.assertAlmostEqual(delta[0,0,4],6.0206,places=4)
        self.assertEqual(compare(data,7)[0][0,4],1)

    def test_grid_and_outlier(self):
        import numpy as np
        from radar_change import compare
        data = np.ones((2,2,5,5))
        data[1,:,1,1] = 1000
        self.assertEqual(compare(data)[0].item(),1)
        with self.assertRaises(ValueError):
            compare(data[:,:,:4,:])
