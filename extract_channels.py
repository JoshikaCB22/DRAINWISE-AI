"""Build a compact channel inventory from an OSM regional PBF covering Chennai."""
import argparse
import hashlib
from datetime import datetime
import json
from pathlib import Path

from pilot import WINDOWS, convert

TAGS = ("drain","ditch","canal")
PAD = .004


def expanded(area):
    s,w,n,e = WINDOWS[area]
    return [round(z,6) for z in (s-PAD,w-PAD,n+PAD,e+PAD)]


def extract(path):
    import osmium as osm
    from shapely.geometry import box, LineString

    processor = osm.FileProcessor(str(path),osm.osm.WAY)
    stamp = processor.header.get("osmosis_replication_timestamp")
    if not stamp:
        raise ValueError("Missing OSM replication timestamp")
    ways = []
    needed = set()
    for way in processor.with_filter(osm.filter.TagFilter(*[("waterway",tag) for tag in TAGS])):
        refs = [n.ref for n in way.nodes]
        ways.append((way.id,way.tags["waterway"],way.tags.get("name"),refs))
        needed.update(refs)
    nodes = {}
    for node in osm.FileProcessor(str(path),osm.osm.NODE).with_filter(osm.filter.IdFilter(needed)):
        nodes[node.id] = (node.location.lon,node.location.lat)
    regions = {}
    for area in WINDOWS:
        s,w,n,e = expanded(area)
        regions[area] = dict(bounds=[s,w,n,e],ways=[],interior=[])
    selected = {}
    for key,tag,name,refs in ways:
        coords = [nodes[r] for r in refs]
        # Retain long lines crossing a window even when both end nodes lie outside.
        if (max(x for x,y in coords)<80 or min(x for x,y in coords)>81 or
                max(y for x,y in coords)<12 or min(y for x,y in coords)>14):
            continue
        line = LineString(coords)
        for area,region in regions.items():
            s,w,n,e = region["bounds"]
            if line.intersection(box(w,s,e,n)).length==0:
                continue
            region["ways"].append(key)
            s,w,n,e = WINDOWS[area]
            if line.intersection(box(w,s,e,n)).length>0:
                region["interior"].append(key)
            selected[key] = [tag,name,[[r,*coords[i]] for i,r in enumerate(refs)]]
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream,"sha256").hexdigest()
    return dict(source=path.name,sha256=digest,snapshot=stamp,regions=regions,ways=selected,
                attribution="OpenStreetMap contributors (ODbL), via Geofabrik")


def source_path(folder):
    local = folder/"channel-source.json"
    return local if local.exists() else Path(__file__).with_name("channel-source.json")


def channel_layer(folder, area):
    path = source_path(folder)
    if not path.exists():
        return None
    raw = json.loads(path.read_bytes())
    region = raw["regions"][area]
    if region["bounds"] != expanded(area) or not set(region["interior"]) <= set(region["ways"]):
        raise ValueError("Channel source does not match the pilot bounds")
    stamp = raw["snapshot"]
    if not datetime.fromisoformat(stamp).tzinfo or len(raw["sha256"])!=64:
        raise ValueError("Invalid regional provenance")
    elements = []
    for key in region["ways"]:
        tag,name,nodes = raw["ways"][str(key)]
        if tag not in TAGS:
            raise ValueError("Unexpected channel class")
        elements.append(dict(type="way",id=key,tags=dict(name=name,waterway=tag),
                             nodes=[n[0] for n in nodes],
                             geometry=[dict(lon=x,lat=y) for _,x,y in nodes]))
    layer = convert(dict(osm3s=dict(timestamp_osm_base=stamp),elements=elements),area) if elements else dict(features=[])
    layer["channel_context"] = dict(bounds=region["bounds"],snapshot=stamp,
                                    interior_ways=len(region["interior"]),source_sha256=raw["sha256"])
    return layer


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("pbf",type=Path)
    args = parser.parse_args()
    result = extract(args.pbf)
    print(result["snapshot"],result["regions"])
    Path("data").mkdir(exist_ok=True)
    Path("data/channel-source.json").write_text(json.dumps(result,separators=(",",":"))+"\n")
