import json
import os

from shapely.geometry import shape
from shapely.validation import make_valid


def load_zones(path, industrial_classes=("Kawasan Industri",)):
    """Read one GeoJSON file and return (zones, repaired_count).

    Each zone is a dict with: name, kecamatan, regency, regulation,
    industrial (True/False) and geometry. Invalid shapes are repaired.
    """
    with open(path, encoding="utf-8") as f:
        data = json.load(f)

    industrial = set(industrial_classes)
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
            "kecamatan": props.get("WADMKC"),
            "regency": props.get("WADMKK"),
            "regulation": props.get("NOTHPR"),
            "industrial": props["NAMOBJ"] in industrial,
            "geometry": geom,
        })
    return zones, repaired


def load_areas(config_path="areas.json"):
    """Load every area listed in areas.json. Returns (zones, areas_info).

    A missing file is skipped with a warning, so one bad entry does not
    stop the others from loading.
    """
    base = os.path.dirname(os.path.abspath(config_path))
    with open(config_path, encoding="utf-8") as f:
        config = json.load(f)

    all_zones = []
    info = []
    for area in config["areas"]:
        path = os.path.join(base, area["file"])
        if not os.path.exists(path):
            print(f"WARNING: skipping '{area['name']}', file not found: {area['file']}")
            continue
        zones, repaired = load_zones(path, area.get("industrial_classes", ["Kawasan Industri"]))
        for z in zones:
            z["area"] = area["name"]
        all_zones.extend(zones)
        info.append({"name": area["name"], "file": area["file"],
                     "polygons": len(zones), "repaired": repaired})
    return all_zones, info


if __name__ == "__main__":
    zones, info = load_areas()
    for a in info:
        print(f"{a['name']}: {a['polygons']} polygons, {a['repaired']} repaired")
    print("total zones:", len(zones))
    print("industrial zones:", sum(1 for z in zones if z["industrial"]))
