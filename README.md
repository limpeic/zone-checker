# Gistaru zone checker

Checks whether a coordinate is in an industrial zone, using the government spatial plans (RTRW) from ATR/BPN GISTARU.

## Run

    source .venv/bin/activate
    python3 app.py          # then open http://127.0.0.1:5000/

Quick test without the server: `python3 try_checker.py -6.1261 106.2862`

## Covered areas

Listed in `areas.json`. Each entry has a name, a GeoJSON file in `data/`, and the class names that count as industrial (they differ between regencies, e.g. "Kawasan Industri" in Serang and "Kawasan Peruntukan Industri" in Lebak).

## Add a new area

1. List layers for the province service:
   `python3 fetch_area.py --service 025_RTR_KABUPATEN_KOTA_PROVINSI_BANTEN/_3600_BANTEN_PR_PERDA --list-layers`
2. (Optional) list a layer's kecamatan: add `--layer 1 --list-kecamatan`
3. Download it (whole layer, or only some kecamatan with `--kecamatan "Kecamatan A,Kecamatan B"`):
   `python3 fetch_area.py --service ... --layer 1 --out data/gistaru_new_area.geojson`
4. Find the industrial class name in the new file and add an entry to `areas.json`.
5. Restart the server.

Big layers (tens of thousands of polygons) can be 150 MB or more. GitHub rejects files over 100 MB, so download only the kecamatan you need.

Data caveat: plan boundaries are approximate. Always verify near an edge.
