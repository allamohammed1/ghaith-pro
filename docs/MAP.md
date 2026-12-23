# World map: running and changing sources

Run with Docker Compose (see README), then open `/map`. The page is public and reads no project data.

## Place search
Off by default. Set `GEOCODER_URL` to a Nominatim-compatible https endpoint that needs no key.
The public server also needs `GEOCODER_LOW_VOLUME=1`: at most 1 request per second for all visitors together,
no autocomplete. The browser only spaces its own requests; for real traffic host your own or use a paid provider.
Policy: https://operations.osmfoundation.org/policies/nominatim/

## Changing a map layer
1. Edit `BASES` in `django_app/core/web/map.js` (URL, maximum zoom, resolution, credit).
2. Add the host to `TILES` in `django_app/config/urls.py`, otherwise the browser blocks it.
3. Check the provider's licence and limits, then run `python manage.py test core` and open `/map`.

Terrain: the `heights` function in `map.js` (Terrarium encoding, levels 0-13).

## Existing API clients
`description` and `contact` are optional in the API (the web form requires them).
Free category names are accepted unless `STRICT_CATEGORIES=1`. The web form offers the built-in list only,
so older stock under other names matches requests sent through the API with that same name.

## Rollback
Keep the previous release. The new columns are optional; before going back run `python manage.py migrate core 0004`
(this deletes stored descriptions and contacts, so back up the database first).
