"""Aggregate ESA WorldCover 2021 class 80 by radar block, using source pixel centres."""
import hashlib
import json
import shutil
from pathlib import Path
from urllib.request import urlopen

import numpy as np
import rasterio
from rasterio.windows import from_bounds

URL = ("https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/"
       "ESA_WorldCover_10m_2021_v200_N12E078_Map.tif")
SHA = "dde192f3e4fdba4e8fe5f4efb9dfa9f1756dc148f39084986e56f0fc0059ee5a"


def aggregate(values, x, y, bounds, shape):
    west, south, east, north = bounds
    h, w = shape
    col = np.floor((x-west)*w/(east-west)).astype(int)
    row = np.floor((north-y)*h/(north-south)).astype(int)
    inside = ((row>=0)&(row<h))[:,None] & ((col>=0)&(col<w))[None,:]
    ids = (row[:,None]*w + col[None,:])[inside]
    def count(mask):
        return np.bincount(ids[mask], minlength=h*w).reshape(shape)
    samples = values[inside]
    total = count(np.ones_like(samples,dtype=bool))
    water = count(samples==80)
    return np.select([(total==0)|(count(samples==0)>0),water*2>=total,water>0],
                     [3,2,1],default=0)


def verified_tile():
    tile = Path("data/worldcover-2021.tif")
    tile.parent.mkdir(exist_ok=True)
    if not tile.exists():
        tmp = tile.with_suffix(".tmp")
        with urlopen(URL,timeout=120) as response, tmp.open("wb") as stream:
            shutil.copyfileobj(response,stream)
        if hashlib.sha256(tmp.read_bytes()).hexdigest()!=SHA:
            raise ValueError("Unexpected WorldCover download")
        tmp.replace(tile)
    if hashlib.sha256(tile.read_bytes()).hexdigest()!=SHA:
        raise ValueError("Unexpected WorldCover tile")
    return tile


def main():
    tile = verified_tile()
    radar = json.loads(Path("ui/radar-grid.json").read_text())
    codes = np.array([list(row) for row in radar["rows"]],dtype=int)
    with rasterio.open(tile) as src:
        window = from_bounds(*radar["bounds"], transform=src.transform).round_offsets().round_lengths()
        pixels = src.read(1,window=window)
        t = src.window_transform(window)
        x = t.c+t.a*(np.arange(pixels.shape[1])+.5)
        y = t.f+t.e*(np.arange(pixels.shape[0])+.5)
        classes = aggregate(pixels,x,y,radar["bounds"],codes.shape)
    output = dict(bounds=radar["bounds"],rows=["".join(map(str,row)) for row in classes],
                  labels=["No mapped water","Under 50% water","At least 50% water","Unknown coverage"],
                  colors=["transparent","#73c6ff","#2351ed","#ffce62"])
    Path("data/water-grid.json").write_text(json.dumps(output,indent=2)+"\n")
    print("All blocks",np.bincount(classes.ravel(),minlength=4))
    print("Both decreased",np.bincount(classes[codes==3],minlength=4))


if __name__=="__main__":
    main()
