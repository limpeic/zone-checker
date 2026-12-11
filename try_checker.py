import sys
from checker import ZoneChecker

c = ZoneChecker()
lat, lon = float(sys.argv[1]), float(sys.argv[2])
r = c.check(lat, lon)
print("zone:", r["zone"], "|", r["kecamatan"], "|", r["regency"], "| industrial:", r["industrial"])
print("also in:", r["also_in"])
for n in r["notes"]:
    print("note:", n)
print("outline:", r["outline"]["type"] if r["outline"] else None)
