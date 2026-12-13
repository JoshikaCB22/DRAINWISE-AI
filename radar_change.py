"""October 2024 Sentinel-1 change screen. Independent of street labels."""
import csv
import json
import hashlib
from pathlib import Path
from urllib.request import urlopen

import numpy as np
import rasterio
from pilot import WINDOWS

EXTENT = (80.184, 12.922, 80.235, 12.989)
DATES = ("2024-10-07", "2024-10-19")
COLORS = ["#c5cbd0","#e6eceb","#897c9d","#007c9c","#bb5824"]
LABELS = ["Missing data","Both below threshold","Mixed response","Both decreased","Both increased"]


def read(path):
    with rasterio.open(path) as src:
        if (src.crs != "EPSG:4326" or src.shape != (740,550) or src.count != 2
                or not src.transform.almost_equals(rasterio.transform.from_bounds(*EXTENT,550,740),1e-10)):
            raise ValueError("Unexpected radar grid or mask")
        a = src.read(1)
        return np.where((src.read(2)>0) & (a>0) & np.isfinite(a),a,np.nan)


def compare(stack, threshold=3):
    # Date, polarization, north-to-south rows, west-to-east columns.
    dates, bands, h, w = stack.shape
    if (dates,bands)!=(2,2) or h%5 or w%5:
        raise ValueError("Need two aligned dual-channel grids divisible by five")
    median = np.median(stack.reshape(2,2,h//5,5,w//5,5),axis=(3,5))
    delta = 10*(np.log10(median[1])-np.log10(median[0]))
    codes = np.full(delta.shape[1:],2,dtype='uint8')
    codes[(np.abs(delta)<threshold).all(axis=0)] = 1
    codes[(delta<=-threshold).all(axis=0)] = 3
    codes[(delta>=threshold).all(axis=0)] = 4
    codes[~np.isfinite(delta).all(axis=0)] = 0
    return codes,delta


def render(codes, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import ListedColormap
    from matplotlib.patches import Rectangle
    fig=plt.figure(figsize=(10,7),facecolor='white')
    ax=fig.add_axes([.065,.13,.45,.76])
    w,s,e,n=EXTENT
    ax.imshow(codes,extent=(w,e,s,n),origin="upper",interpolation="nearest",
              cmap=ListedColormap(COLORS),vmin=0,vmax=4,aspect=1.026)
    ax.tick_params(labelsize=8)
    ax.set_xticks([80.19,80.21,80.23])
    ax.set_yticks([12.93,12.95,12.97,12.98])
    for name,(south,west,north,east) in WINDOWS.items():
        ax.add_patch(Rectangle((west,south),east-west,north-south,fill=False,color='#173342'))
        ax.text(west+.0006,north-.0006,name,va="top",fontsize=9,color="white",
                bbox=dict(facecolor="#173342",edgecolor="none",pad=2))
    fig.text(.065,.935,"Chennai   /   Radar change across three pilot areas",size=19,weight="bold",color="#173342")
    def line(y,t,size=11,bold=False):
        fig.text(.55,y,t,fontsize=size,weight="bold" if bold else "normal",color="#173342")
    line(.85,"7 → 19 October 2024",16,True)
    line(.80,"Sentinel-1  ·  VV and VH  ·  06:02 IST")
    line(.73,"Share of all blocks in the map",12,True)
    for j,k in enumerate([3,4,2,1,0]):
        y=.67-.055*j
        fig.add_artist(Rectangle((.55,y-.003),.019,.026,color=COLORS[k],transform=fig.transFigure))
        fig.text(.59,y,LABELS[k],size=11)
        fig.text(.94,y,f"{np.mean(codes==k):.1%}",ha="right",size=11,weight="bold")
    line(.37,"Interpret with caution",13,True)
    line(.315,"Each block spans about 50 m. Both channels",10)
    line(.28,"must change by at least 3 dB in the same",10)
    line(.245,"direction to count as an increase or decrease.",10)
    line(.18,"Neither pass captured the 14–16 October",10,True)
    line(.145,"storm. These colors cannot confirm flooding.",10,True)
    fig.text(.065,.045,"Modified Copernicus Sentinel data (2024) via Microsoft Planetary Computer   •   WGS84 longitude and latitude",size=9)
    fig.savefig(path,dpi=140)
    plt.close(fig)


def main():
    folder=Path("data/radar-oct")
    folder.mkdir(parents=True,exist_ok=True)
    with open("radar-inventory.csv",newline="") as stream:
        rows=list(csv.DictReader(stream))
    arrays=[]
    for day in DATES:
        item, = [r for r in rows if r["time_ist"].startswith(day) and r["collection"]=="sentinel-1-rtc"
                 and r["orbit"]=="92" and r["direction"]=="descending" and all(r[a]=="full" for a in WINDOWS)]
        for band in ("vv","vh"):
            url=("https://planetarycomputer.microsoft.com/api/data/v1/item/bbox/"
                 +",".join(map(str,EXTENT))+".tif?collection=sentinel-1-rtc&item="
                 +item["source"].split("/")[-1]+"&assets="+band+"&width=550&height=740")
            path=folder/f"{day}-{band}.tif"
            if not path.exists():
                with urlopen(url,timeout=90) as response:
                    tmp=path.with_suffix(".tmp")
                    tmp.write_bytes(response.read())
                read(tmp)
                tmp.replace(path)
            arrays.append(read(path))
            print(path,hashlib.sha256(path.read_bytes()).hexdigest())
    stack=np.stack(arrays).reshape(2,2,740,550)
    codes,delta=compare(stack)
    for threshold in (2,3,4):
        print(threshold,np.bincount(compare(stack,threshold)[0].ravel(),minlength=5))
    print("Median dB change",np.nanmedian(delta,axis=(1,2)))
    render(codes,folder/"change.png")
    grid = dict(bounds=EXTENT, dates=DATES, colors=COLORS, labels=LABELS,
                rows=["".join(map(str,row)) for row in codes])
    (folder/"radar-grid.json").write_text(json.dumps(grid,indent=2)+"\n")
    with rasterio.open(folder/"changes.tif","w",driver="GTiff",height=148,width=110,
                       count=3,crs="EPSG:4326",dtype="float32",nodata=np.nan,
                       transform=rasterio.transform.from_bounds(*EXTENT,110,148)) as dst:
        dst.write(np.where(codes>0,np.stack([*delta,codes]),np.nan).astype("float32"))
        dst.descriptions=("VV change dB","VH change dB","Review category 1-4")


if __name__=="__main__":
    main()
