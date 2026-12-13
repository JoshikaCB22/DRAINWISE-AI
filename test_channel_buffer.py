import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from extract_channels import channel_layer,expanded
from drainage import analyse
from features import context,project
from pilot import WINDOWS


class Buffer(unittest.TestCase):
    def test_original_and_buffered_windows(self):
        area = "Madipakkam"
        s,w,n,e = WINDOWS[area]
        point = project((w,(s+n)/2))
        info = dict(bounds=expanded(area),interior_ways=1)
        self.assertTrue(context(area,point,[])[-1])
        self.assertFalse(context(area,point,[],info)[-1])
        self.assertTrue(context(area,project((w-.0039,s)),[],info)[-1])
        self.assertIsNone(context(area,point,[],info)[2])

    def test_peripheral_only(self):
        area = "Pallikaranai"
        info = dict(bounds=expanded(area),interior_ways=0)
        point = project((80.21,12.948))
        x,y = point
        for distance,expected in [(200,200),(250,250),(251,None)]:
            edges=[((x-1,y+distance),(x+1,y+distance))]
            self.assertEqual(context(area,point,edges,info)[2],expected)
        with self.assertRaises(ValueError):
            context(area,point,[],dict(info,bounds=[0,0,90,90]))

    def test_channel_source_and_empty_window(self):
        area = "Pallikaranai"
        region = dict(bounds=expanded(area),ways=[1],interior=[])
        raw = dict(snapshot="2026-12-12T12:00:00Z",sha256="a"*64,regions={area:region},
                   ways={"1":["drain",None,[[10,80.21,12.949],[11,80.212,12.949]]]})
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root/"channel-source.json"
            def summary():
                path.write_text(json.dumps(raw))
                return analyse(channel_layer(root,area),area)["summary"]
            self.assertEqual(summary()["coverage"],"peripheral_only")
            region["ways"]=[]
            self.assertEqual(summary()["coverage"],"no_mapped_channels")
            region["bounds"]=[0,0,0,0]
            with self.assertRaises(ValueError):
                summary()

    def test_stale_channel_metadata_rejected(self):
        from features import streets
        from unittest.mock import patch
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for suffix in ("",".drainage"):
                (root/f"Velachery{suffix}.geojson").write_text('{"features":[]}')
            with patch("features.channel_layer",return_value={"channel_context":{"snapshot":"different"}}):
                with self.assertRaisesRegex(ValueError,"Channel source changed"):
                    list(streets(root,"Velachery"))

    def test_all_original_corners_have_full_disk_in_expanded_search(self):
        for area,(south,west,north,east) in WINDOWS.items():
            info = dict(bounds=expanded(area),interior_ways=1)
            for lon in (west,east):
                for lat in (south,north):
                    self.assertFalse(context(area,project((lon,lat)),[],info)[-1])
