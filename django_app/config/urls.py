import os
from pathlib import Path
from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.urls import include, path

WEB = Path(__file__).resolve().parent.parent / "core" / "web"

CDN = "https://cdn.jsdelivr.net/npm/cesium@1.131.0/"
TILES = ("https://tiles.maps.eox.at https://tile.openstreetmap.org https://a.tile.opentopomap.org "
         "https://s3.amazonaws.com/elevation-tiles-prod/ https://ibasemaps-api.arcgis.com")
# Only the map page may reach third parties; the rest of the site stays 'self'.
MAP_CSP = (f"default-src 'self'; script-src 'self' blob: 'wasm-unsafe-eval' {CDN}; worker-src blob: {CDN}; "
           f"style-src 'self' 'unsafe-inline'; img-src 'self' data: blob: {TILES} {CDN}; "
           f"connect-src 'self' blob: data: {TILES} {CDN}; frame-ancestors 'self'")

def map_page(request):
    response = HttpResponse((WEB / "map.html").read_bytes(), content_type="text/html; charset=utf-8")
    extra = f"; connect-src 'self' blob: data: {TILES} {CDN} {settings.GEOCODER_URL}/" if settings.GEOCODER_URL else ""
    base = "; ".join(p for p in MAP_CSP.split("; ") if not (extra and p.startswith("connect-src")))
    response["Content-Security-Policy"] = base + extra
    # Tile servers require a Referer; send the origin only.
    response["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response

def map_config(request):
    return JsonResponse({"geocoder": settings.GEOCODER_URL, "esri": os.environ.get("ESRI_API_KEY", "")})

def asset(name, kind):
    def view(request):
        response = HttpResponse((WEB / name).read_bytes(), content_type=f"{kind}; charset=utf-8")
        response["Content-Security-Policy"] = "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'"
        return response
    return view

urlpatterns = [path("", asset("index.html", "text/html")), path("app.js", asset("app.js", "text/javascript")),
               path("guide.js", asset("guide.js", "text/javascript")),
               path("cooperation.svg", asset("cooperation.svg", "image/svg+xml")),
               path("icon.svg", asset("icon.svg", "image/svg+xml")),
               path("icon-192.png", asset("icon-192.png", "image/png")), path("icon-512.png", asset("icon-512.png", "image/png")),
               path("app.webmanifest", asset("app.webmanifest", "application/manifest+json")),
               path("hero.svg", asset("hero.svg", "image/svg+xml")), path("hub.js", asset("hub.js", "text/javascript")), path("theme.css", asset("theme.css", "text/css")), path("pulse.js", asset("pulse.js", "text/javascript")),
               path("notify.js", asset("notify.js", "text/javascript")),
               path("i18n.js", asset("i18n.js", "text/javascript")),
               path("help", asset("help.html", "text/html")), path("help.js", asset("help.js", "text/javascript")),
               path("agents", asset("agents.html", "text/html")), path("agents.js", asset("agents.js", "text/javascript")),
               path("map", map_page), path("map.json", map_config), path("map.js", asset("map.js", "text/javascript")),
               path("map.css", asset("map.css", "text/css")), path("api/v1/", include("core.urls"))]
