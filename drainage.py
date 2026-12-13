"""Review channel topology within each OSM extract, without inferring flow."""
import json
import math
from itertools import combinations
from pathlib import Path

import networkx as nx

from pilot import WINDOWS
from extract_channels import channel_layer


def distance(a, b):
    lon, lat = a
    x, y = b
    return 111195 * math.hypot((lon-x)*math.cos(math.radians((lat+y)/2)), lat-y)


def analyse(layer, area, radius=50):
    graph = nx.MultiGraph()
    locations = {}
    links = {}
    for feature in layer["features"]:
        props = feature["properties"]
        if props["kind"] != "channel":
            continue
        key = feature["id"]
        if key in links or props["area"] != area:
            raise ValueError("Duplicate channel ID or incorrect area")
        coords = feature["geometry"]["coordinates"]
        u, v = props["first_node"], props["last_node"]
        for node, point in [(u, coords[0]), (v, coords[-1])]:
            if locations.setdefault(node, point) != point:
                raise ValueError(f"Inconsistent coordinates at OSM node {node}")
        graph.add_edge(u, v, key=key)
        links[key] = feature

    components = sorted(nx.connected_components(graph), key=min)
    group = {n: min(nodes) for nodes in components for n in nodes}
    bridges = {frozenset(edge) for edge in nx.bridges(graph)} if links else set()
    lines = []
    for key, feature in links.items():
        props = feature["properties"]
        u, v = props["first_node"], props["last_node"]
        bridge = frozenset((u, v)) in bridges
        pairs = 0
        if bridge:
            # Count node pairs losing connectivity if this one link disappears.
            graph.remove_edge(u, v, key)
            pairs = len(nx.node_connected_component(graph, u)) * len(nx.node_connected_component(graph, v))
            graph.add_edge(u, v, key=key)
        lines.append(dict(feature, properties=dict(props, component=group[u],
                          cut_link=bridge, separated_pairs=pairs, hydraulic_status="unknown")))
    lines.sort(key=lambda f: (-f["properties"]["separated_pairs"], f["id"]))

    ends = sorted(n for n, degree in graph.degree if degree == 1)
    gaps = []
    for u, v in combinations(ends, 2):
        if group[u] == group[v]:
            continue
        metres = distance(locations[u], locations[v])
        if metres <= radius:
            gaps.append(dict(nodes=[u, v], distance_m=round(metres, 1)))
    points = []
    south, west, north, east = WINDOWS[area]
    for n in sorted(graph):
        x, y = locations[n]
        degree = graph.degree[n]
        kind = "endpoint" if degree == 1 else "junction" if degree >= 3 else "continuation"
        points.append(dict(type="Feature", id=n, geometry=dict(type="Point", coordinates=[x, y]),
                           properties=dict(kind=kind, degree=degree, component=group[n],
                                           outside_window=not (west <= x <= east and south <= y <= north))))
    summary = dict(area=area, coverage="mapped" if links else "no_mapped_channels",
                   segments=len(links), nodes=len(graph), components=len(components),
                   junctions=sum(d >= 3 for _, d in graph.degree), endpoints=len(ends),
                   cut_links=len(bridges), review_radius_m=radius, nearby_ends=gaps)
    if "channel_context" in layer:
        summary["channel_context"] = layer["channel_context"]
        if links and not layer["channel_context"]["interior_ways"]:
            summary["coverage"] = "peripheral_only"
    return dict(type="FeatureCollection", features=lines+points, summary=summary)


if __name__ == "__main__":
    folder = Path("data")
    for name in WINDOWS:
        layer = channel_layer(folder,name) or json.loads((folder / f"{name}.geojson").read_bytes())
        result = analyse(layer, name)
        (folder / f"{name}.drainage.geojson").write_text(json.dumps(result, allow_nan=False))
        print(json.dumps(result["summary"]))
