import sys
from checker import ZoneChecker

c = ZoneChecker("data/gistaru_serang_rtrw.geojson")
lat, lon = float(sys.argv[1]), float(sys.argv[2])
r = c.check(lat, lon)
print("zone:", r["zone"], "|", r["kecamatan"])
print("also in:", r["also_in"])
for n in r["notes"]:
    print("note:", n)
print("outline:", r["outline"]["type"] if r["outline"] else None)
