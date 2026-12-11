"""Download one area from the GISTARU spatial plan service as GeoJSON.

Examples (run from the zone-checker folder, with the venv on):

  # 1. See which layers a province's service has
  python3 fetch_area.py --service 025_RTR_KABUPATEN_KOTA_PROVINSI_BANTEN/_3600_BANTEN_PR_PERDA --list-layers

  # 2. See the kecamatan inside one layer
  python3 fetch_area.py --service 025_RTR_KABUPATEN_KOTA_PROVINSI_BANTEN/_3600_BANTEN_PR_PERDA --layer 1 --list-kecamatan

  # 3. Download a whole layer, or only some kecamatan
  python3 fetch_area.py --service 025_RTR_KABUPATEN_KOTA_PROVINSI_BANTEN/_3600_BANTEN_PR_PERDA --layer 1 \
      --kecamatan "Kecamatan Maja,Kecamatan Cibadak" --out data/gistaru_lebak_more.geojson

After downloading, add an entry for the file to areas.json.
"""
import argparse
import json
import urllib.parse
import urllib.request

BASE = "https://gistaru.atrbpn.go.id/arcgis/rest/services"
PROXY = "https://gistaru.atrbpn.go.id/proxy_rtronline/run.ashx?"
PAGE = 1000  # the server returns at most 1000 features per request


def get_json(url):
    with urllib.request.urlopen(url, timeout=120) as r:
        return json.loads(r.read().decode("utf-8"))


def layer_url(service, layer=None):
    url = f"{BASE}/{service}/MapServer"
    if layer is not None:
        url += f"/{layer}"
    return PROXY + url


def query(service, layer, **params):
    return get_json(layer_url(service, layer) + "/query?" + urllib.parse.urlencode(params))


def where_clause(kecamatan):
    if not kecamatan:
        return "1=1"
    names = ", ".join("'" + k.strip().replace("'", "''") + "'" for k in kecamatan.split(","))
    return f"WADMKC IN ({names})"


def fetch_features(service, layer, where, precision=6):
    count = query(service, layer, where=where, returnCountOnly="true", f="json")["count"]
    print(f"Server reports {count} polygons.")
    features = []
    for offset in range(0, count, PAGE):
        page = query(service, layer, where=where, outFields="*", returnGeometry="true",
                     outSR=4326, geometryPrecision=precision, orderByFields="OBJECTID",
                     resultOffset=offset, resultRecordCount=PAGE, f="geojson")
        features.extend(page["features"])
        print(f"  fetched {len(features)} / {count}")
    ids = {f["properties"]["OBJECTID"] for f in features}
    if len(features) != count or len(ids) != count:
        raise SystemExit(f"Mismatch: expected {count}, got {len(features)} ({len(ids)} unique). Not saving.")
    return features


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--service", required=True, help="e.g. 025_RTR_KABUPATEN_KOTA_PROVINSI_BANTEN/_3600_BANTEN_PR_PERDA")
    p.add_argument("--layer", type=int, help="layer number inside the service")
    p.add_argument("--kecamatan", help='comma-separated, e.g. "Kecamatan Maja,Kecamatan Cibadak"')
    p.add_argument("--out", help="output .geojson path")
    p.add_argument("--precision", type=int, default=6, help="decimal places for coordinates (6 is about 0.1 m)")
    p.add_argument("--list-layers", action="store_true")
    p.add_argument("--list-kecamatan", action="store_true")
    a = p.parse_args()

    if a.list_layers:
        for layer in get_json(layer_url(a.service) + "?f=json")["layers"]:
            print(layer["id"], layer["name"])
        return
    if a.layer is None:
        raise SystemExit("Give --layer (use --list-layers to see them).")
    if a.list_kecamatan:
        r = query(a.service, a.layer, where="1=1", outFields="WADMKC", returnDistinctValues="true",
                  returnGeometry="false", f="json")
        for name in sorted(f["attributes"]["WADMKC"] for f in r["features"]):
            print(name)
        return
    if not a.out:
        raise SystemExit("Give --out, e.g. --out data/gistaru_lebak_more.geojson")

    features = fetch_features(a.service, a.layer, where_clause(a.kecamatan), a.precision)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump({"type": "FeatureCollection", "features": features}, f)
    print(f"Saved {len(features)} polygons to {a.out}. Now add it to areas.json.")


if __name__ == "__main__":
    main()
