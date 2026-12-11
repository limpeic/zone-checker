import json
from shapely.geometry import shape
from shapely.validation import make_valid


def load_zones(path):
    """Read the Serang GeoJSON and return a list of zones.

    Each zone is a dict with: name, kecamatan, regulation, geometry.
    Invalid shapes (e.g. a boundary that crosses itself) are repaired.
    """
    with open(path, encoding="utf-8") as f:
        data = json.load(f)

    zones = []
    repaired = 0
    for feature in data["features"]:
        geom = shape(feature["geometry"])
        if not geom.is_valid:
            geom = make_valid(geom)
            repaired += 1
        props = feature["properties"]
        zones.append({
            "name": props["NAMOBJ"],
            "kecamatan": props["WADMKC"],
            "regulation": props["NOTHPR"],
            "geometry": geom,
        })
    return zones, repaired


if __name__ == "__main__":
    import sys
    zones, repaired = load_zones(sys.argv[1])
    print("zones loaded:", len(zones))
    print("shapes repaired:", repaired)
    print("still invalid:", sum(1 for z in zones if not z["geometry"].is_valid))
    print("first zone:", zones[0]["name"], "|", zones[0]["kecamatan"])
