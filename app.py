from flask import Flask, jsonify, request, send_from_directory
from shapely.geometry import mapping
from shapely.ops import unary_union

from checker import ZoneChecker
from locparse import LocationError, extract_coordinates

app = Flask(__name__)

# Load every area listed in areas.json once, when the server starts.
checker = ZoneChecker("areas.json")

# Outer outline of everything we cover, simplified so it is small (about 58 KB).
COVERAGE = mapping(unary_union([z["geometry"] for z in checker.zones]).simplify(0.0005))


@app.after_request
def allow_browser_pages(response):
    # Lets a web page on another address call this server (needed for the map page later).
    response.headers["Access-Control-Allow-Origin"] = "*"
    return response


@app.get("/")
def home():
    return send_from_directory("static", "index.html")


@app.get("/manifest.webmanifest")
def manifest():
    return send_from_directory("static", "manifest.webmanifest", mimetype="application/manifest+json")


@app.get("/sw.js")
def service_worker():
    # Served from the root so it can control the whole site.
    return send_from_directory("static", "sw.js", mimetype="text/javascript")


@app.get("/coverage")
def coverage():
    return jsonify(COVERAGE)


@app.get("/areas")
def areas():
    return jsonify([x["name"] for x in checker.areas])


@app.get("/health")
def health():
    return jsonify({"status": "ok", "zones": len(checker.zones), "areas": checker.areas})


@app.post("/parse")
def parse():
    text = (request.get_json(silent=True) or {}).get("text", "")
    try:
        lat, lon = extract_coordinates(text)
    except LocationError as e:
        return jsonify({"error": str(e)}), 400
    return jsonify({"lat": lat, "lon": lon})


@app.get("/check")
def check():
    try:
        lat = float(request.args["lat"])
        lon = float(request.args["lon"])
    except (KeyError, ValueError):
        return jsonify({"error": "Give lat and lon as numbers, e.g. /check?lat=-6.17&lon=106.30"}), 400

    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return jsonify({"error": "lat must be -90 to 90 and lon must be -180 to 180"}), 400

    result = checker.check(lat, lon)

    # The outline can be large; skip it with ?outline=false when you only need the text.
    if request.args.get("outline", "true").lower() == "false":
        result["outline"] = None
        for n in result["nearby"]:
            n["outline"] = None
    return jsonify(result)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
