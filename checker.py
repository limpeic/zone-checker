from pyproj import Transformer
from shapely.geometry import Point, mapping
from shapely.ops import transform
from shapely.strtree import STRtree

from loader import load_areas

# Serang is in UTM zone 48S (meters). Lat/lon degrees can't give meters.
_to_meters = Transformer.from_crs("EPSG:4326", "EPSG:32748", always_xy=True).transform
_to_degrees = Transformer.from_crs("EPSG:32748", "EPSG:4326", always_xy=True).transform

NEAR_METERS = 50   # warn if a different zone is closer than this
ROUND_TO = 5       # round the distance to the nearest 5 m
CLIP_METERS = 300  # nearby zones are drawn only within this distance of the point


class ZoneChecker:
    def __init__(self, config_path="areas.json"):
        self.zones, self.areas = load_areas(config_path)
        # Same shapes, but in meters, so distances are real meters.
        self.metric = [transform(_to_meters, z["geometry"]) for z in self.zones]
        self.tree = STRtree(self.metric)

    def check(self, lat, lon):
        x, y = _to_meters(lon, lat)
        point = Point(x, y)

        # Zones the point is inside.
        inside = [int(i) for i in self.tree.query(point, predicate="intersects")]
        # If a point sits in more than one zone, the smallest one is the most specific.
        inside.sort(key=lambda i: self.metric[i].area)

        result = {"lat": lat, "lon": lon, "zone": None, "kecamatan": None,
                  "regency": None, "industrial": False, "regulation": None, "also_in": [], "notes": [], "outline": None, "nearby": []}

        if inside:
            main = self.zones[inside[0]]
            result["zone"] = main["name"]
            result["kecamatan"] = main["kecamatan"]
            result["regency"] = main["regency"]
            result["industrial"] = main["industrial"]
            result["regulation"] = main["regulation"]
            result["also_in"] = sorted({self.zones[i]["name"] for i in inside[1:]
                                        if self.zones[i]["name"] != main["name"]})
            result["outline"] = mapping(main["geometry"])
            skip = {self.zones[i]["name"] for i in inside}
        else:
            result["notes"].append("Not inside any covered area. Covered: " + ", ".join(a["name"] for a in self.areas) + ".")
            skip = set()

        # Different zones within NEAR_METERS.
        close = {}
        for i in self.tree.query(point.buffer(NEAR_METERS)):
            i = int(i)
            name = self.zones[i]["name"]
            if name in skip:
                continue
            d = point.distance(self.metric[i])
            if d <= NEAR_METERS and d < close.get(name, (1e9, None))[0]:
                close[name] = (d, i)
        window = point.buffer(CLIP_METERS)
        for name, (d, i) in sorted(close.items(), key=lambda kv: kv[1][0]):
            m = round(d / ROUND_TO) * ROUND_TO
            # The nearest piece of that zone, cut to a small window, so the reply stays small.
            piece = transform(_to_degrees, self.metric[i].intersection(window))
            result["nearby"].append({"zone": name, "meters": m, "industrial": self.zones[i]["industrial"],
                                     "outline": mapping(piece)})
            if m == 0:
                result["notes"].append(f"On the boundary with {name}, verify the boundary.")
            else:
                result["notes"].append(f"Within {m} m of {name}, verify the boundary.")
        return result
