from flask import Flask, jsonify, request, send_from_directory

from checker import ZoneChecker

app = Flask(__name__)

# Load the Serang data once, when the server starts (about a second).
checker = ZoneChecker("data/gistaru_serang_rtrw.geojson")


@app.after_request
def allow_browser_pages(response):
    # Lets a web page on another address call this server (needed for the map page later).
    response.headers["Access-Control-Allow-Origin"] = "*"
    return response


@app.get("/")
def home():
    return send_from_directory("static", "index.html")


@app.get("/health")
def health():
    return jsonify({"status": "ok", "zones": len(checker.zones)})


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
    return jsonify(result)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
