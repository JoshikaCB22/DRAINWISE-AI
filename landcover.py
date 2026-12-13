"""Local ESA WorldCover v200 statistics for Chennai street midpoints."""
from functools import lru_cache
from pathlib import Path
import zlib

import numpy as np

FILE = Path(__file__).with_name("cover.bin")
WEST, NORTH = 80.16, 13.01
SCALE = 12000
SHAPE = (1320, 1200)
DX, DY = 111195*np.cos(np.deg2rad(13))/SCALE, 111195/SCALE
CLASSES = {10:"Tree cover", 20:"Shrubland", 30:"Grassland", 40:"Cropland",
           50:"Built-up", 60:"Bare or sparse vegetation", 70:"Snow and ice",
           80:"Permanent water", 90:"Herbaceous wetland", 95:"Mangroves", 100:"Moss and lichen"}


@lru_cache(maxsize=1)
def grid():
    return np.frombuffer(zlib.decompress(FILE.read_bytes()), dtype=np.uint8).reshape(SHAPE)


def measure(data, x, y, radius=100):
    """x and y are fractional pixel coordinates from the upper left corner."""
    h, w = data.shape
    limit = min(x*DX, (w-x)*DX, y*DY, (h-y)*DY)
    if limit < radius:
        return None, None, None
    cover = share = None
    reach = radius
    while True:
        left, top = max(0, int(x-reach/DX)), max(0, int(y-reach/DY))
        block = data[top:int(y+reach/DY)+1, left:int(x+reach/DX)+1]
        xs = np.abs(np.arange(block.shape[1])+left+.5-x)
        ys = np.abs(np.arange(block.shape[0])+top+.5-y)
        if reach == radius:
            cells = block[(ys[:,None]*DY)**2+(xs*DX)**2 <= radius**2]
            counts = np.bincount(cells)
            if cells.size and not counts[0]:
                winners = np.flatnonzero(counts == counts.max())
                cover = CLASSES[int(winners[0])] if len(winners)==1 else "Mixed"
                share = round(100*int((cells==50).sum())/cells.size, 1)
        # Compare distance to cell rectangles, including missing pixels as unknown.
        i, j = np.nonzero((block==80) | (block==0))
        if i.size:
            dist = np.hypot(np.maximum(xs[j]-.5, 0)*DX, np.maximum(ys[i]-.5, 0)*DY)
            nearest = dist.min()
            if nearest <= reach and nearest < limit:
                known = (block[i[dist==nearest], j[dist==nearest]]==80).all()
                return cover, share, round(float(nearest), 1) if known else None
        if reach >= limit:
            return cover, share, None
        reach = min(limit, reach*2)


@lru_cache(maxsize=20000)
def sample(lon, lat):
    return measure(grid(), (lon-WEST)*SCALE, (NORTH-lat)*SCALE)


if __name__ == "__main__":
    import rasterio
    from rasterio.windows import Window
    from water import verified_tile

    with rasterio.open(verified_tile()) as src:
        row, col = src.index(WEST+.5/SCALE, NORTH-.5/SCALE)
        window = Window(col, row, SHAPE[1], SHAPE[0])
        t = src.window_transform(window)
        assert src.crs.to_epsg()==4326 and np.allclose(
            [t.c,t.f,t.a,t.e], [WEST,NORTH,1/SCALE,-1/SCALE], rtol=0, atol=1e-10)
        data = src.read(1, window=window)
        assert data.shape==SHAPE and data.dtype==np.uint8 and set(np.unique(data)) <= set(CLASSES)|{0}
        FILE.write_bytes(zlib.compress(data.tobytes(), 9))
