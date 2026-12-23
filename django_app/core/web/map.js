const C = Cesium, $ = id => document.getElementById(id);
const T = {
ar:{q:"اسم مكان أو: خط العرض، خط الطول",go:"بحث",mode:"2D / 3D",measure:"قياس",pick:"اختر نقطتين",loading:"جارٍ التحميل…",none:"لا توجد نتائج",off:"البحث بالأسماء غير مفعّل",flat:"تعذر تحميل التضاريس؛ السطح المعروض مستوٍ وليس حقيقياً",
 fail:"تعذر الاتصال بالمصدر",coords:"الإحداثيات",elev:"الارتفاع التقريبي",na:"غير متوفر",place:"أقرب وصف معروف",nopl:"لا يوجد اسم مسجل هنا",
 dist:"المسافة على سطح الأرض (خط مباشر، ليست طريقاً)",res:"دقة الصورة",note:"البيانات قد تكون ناقصة أو قديمة. ظهور طريق لا يعني إمكانية المرور.",
 s2:"قمر صناعي (~10 م، 2016)",osm:"طرق وقرى (OSM)",topo:"طبوغرافية",max:"هذه أقصى دقة لهذه الطبقة"},
en:{q:"Place name or: latitude, longitude",go:"Search",mode:"2D / 3D",measure:"Measure",pick:"Pick two points",loading:"Loading…",none:"No results",off:"Place search is not enabled",flat:"Terrain failed to load; the flat surface shown is not real",
 fail:"Source unreachable",coords:"Coordinates",elev:"Approximate elevation",na:"unavailable",place:"Nearest known description",nopl:"No recorded name here",
 dist:"Surface distance (straight line, not a route)",res:"Imagery resolution",note:"Data may be incomplete or old. A mapped road may not be passable.",
 s2:"Satellite (~10 m, 2016)",osm:"Roads and villages (OSM)",topo:"Topographic",max:"Maximum detail for this layer"}};
const query = new URLSearchParams(location.search), embed = query.has("embed");
const phone = matchMedia("(pointer: coarse)").matches;
if (embed) document.documentElement.classList.add("embed");
let lang = (query.get("lang") || localStorage.getItem("lang")) === "en" ? "en" : "ar", measuring = null;
const t = k => T[lang][k];

const BASES = {
  s2:{url:"https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless_3857/default/g/{z}/{y}/{x}.jpg",max:14,res:"~10 m",
      credit:'<a href="https://s2maps.eu">Sentinel-2 cloudless</a> by <a href="https://eox.at">EOX IT Services GmbH</a> (Contains modified Copernicus Sentinel data 2016 &amp; 2017), CC BY 4.0'},
  osm:{url:"https://tile.openstreetmap.org/{z}/{x}/{y}.png",max:19,res:"vector map",
      credit:'© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>'},
  topo:{url:"https://a.tile.opentopomap.org/{z}/{x}/{y}.png",max:17,res:"topographic map",
      credit:'© OpenStreetMap, SRTM · <a href="https://opentopomap.org">OpenTopoMap</a> (CC-BY-SA)'}};

const scratch = new OffscreenCanvas(256, 256).getContext("2d", {willReadFrequently:true});
let busy = 0;
// Elevation: public AWS Terrain Tiles (Terrarium encoding: R*256 + G + B/256 - 32768).
async function heights(x, y, z) {
  const res = await fetch(`https://s3.amazonaws.com/elevation-tiles-prod/terrarium/${z}/${x}/${y}.png`);
  if (!res.ok) throw new Error(res.status);
  const bitmap = await createImageBitmap(await res.blob(), {colorSpaceConversion:"none", premultiplyAlpha:"none"});
  scratch.clearRect(0, 0, 256, 256);
  const ctx = scratch;
  ctx.drawImage(bitmap, 0, 0);
  const d = ctx.getImageData(0, 0, 256, 256).data;
  return (px, py) => { const i = (py * 256 + px) * 4; return d[i] * 256 + d[i+1] + d[i+2] / 256 - 32768; };
}
const tiles = new Map();
const terrain = new C.CustomHeightmapTerrainProvider({
  width:65, height:65, tilingScheme:new C.WebMercatorTilingScheme(),
  // Source stops at level 13. Deeper tiles reuse that ancestor so imagery can keep refining.
  callback:(x, y, level) => {
    if (busy >= 4) return undefined; // Cesium asks again later
    const up = Math.max(0, level - 13), n = 2 ** up, key = `${level - up}/${x >> up}/${y >> up}`;
    if (!tiles.has(key)) {
      if (tiles.size > 64) tiles.clear();
      tiles.set(key, heights(x >> up, y >> up, level - up).catch(err => { tiles.delete(key); throw err; }));
    }
    busy++;
    return tiles.get(key).then(at => {
      const out = new Float32Array(65 * 65), px = i => Math.min(255, Math.floor((i % n) * 256 / n));
      const x0 = px(x), y0 = px(y);
      for (let r = 0; r < 65; r++) for (let c = 0; c < 65; c++)
        out[r * 65 + c] = at(Math.min(255, x0 + Math.floor(c * 4 / n)), Math.min(255, y0 + Math.floor(r * 4 / n)));
      return out;
    }).catch(() => { warn("flat"); return new Float32Array(65 * 65); }).finally(() => { busy--; });
  }
});

function warn(key) { $("warn").textContent = key ? t(key) : ""; }

// CesiumWidget (not Viewer) needs no eval and no Cesium ion account.
const widget = new C.CesiumWidget("globe", {baseLayer:false, terrainProvider:phone ? new C.EllipsoidTerrainProvider() : terrain,
  creditContainer:document.createElement("div"), requestRenderMode:true, msaaSamples:1,
  contextOptions:{webgl:{powerPreference:"high-performance"}}});
const scene = widget.scene, camera = widget.camera;
const points = widget.entities;
scene.globe.baseColor = C.Color.fromCssColorString("#0f1d42"); // failed tiles look neutral, not bright blue
scene.screenSpaceCameraController.minimumZoomDistance = 150; // beyond this the pictures only blur
if (phone) {
  scene.globe.maximumScreenSpaceError = 3; scene.globe.tileCacheSize = 50;
  scene.fog.enabled = false; scene.globe.showGroundAtmosphere = false;
}
// Show failures instead of leaving a silent frozen picture.
function broken(why) {
  console.error("map:", why);
  const b = document.createElement("button"); b.textContent = lang === "ar" ? "توقفت الخريطة. اضغط لإعادة تحميلها" : "The map stopped. Tap to reload";
  b.onclick = () => location.reload(); $("warn").replaceChildren(b);
}
scene.canvas.addEventListener("webglcontextlost", e => { e.preventDefault(); broken("WebGL context lost"); });
scene.renderError.addEventListener((s, error) => broken(error));

function setBase(key) {
  const b = BASES[key];
  widget.imageryLayers.removeAll();
  widget.imageryLayers.addImageryProvider(new C.UrlTemplateImageryProvider({url:b.url, maximumLevel:b.max}));
  $("credits").innerHTML = b.credit + ' · Elevation: <a href="https://github.com/tilezen/joerd/blob/master/docs/attribution.md">Terrain Tiles sources</a>'
    + ' · Search © OSM · <a href="https://www.openstreetmap.org/fixthemap">Report a map issue</a> · CesiumJS';
  scene.requestRender();
}

function labels() {
  document.documentElement.lang = lang; document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
  $("q").placeholder = t("q"); $("search").querySelector("button").textContent = t("go");
  $("mode").textContent = t("mode"); $("measure").textContent = t("measure");
  const chosen = $("base").value || "s2";
  $("base").replaceChildren(...Object.keys(BASES).map(k => new Option(t(k), k)));
  $("base").value = chosen;
}

function mark(lat, lon) { points.add({position:C.Cartesian3.fromDegrees(lon, lat),
  point:{pixelSize:10, color:C.Color.RED, heightReference:C.HeightReference.CLAMP_TO_GROUND, disableDepthTestDistance:Infinity}}); scene.requestRender(); }

// Nominatim's public server allows at most one request per second and no search-as-you-type.
let next = 0; const cache = new Map();
const config = fetch("/map.json").then(r => r.json());
// High resolution imagery, only when the operator supplies an ArcGIS Location Platform key.
config.then(({esri}) => {
  if (!esri) return;
  BASES.hd = {url:"https://ibasemaps-api.arcgis.com/arcgis/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}?token=" + encodeURIComponent(esri),
    max:19, res:"varies by area", credit:'Powered by <a href="https://www.esri.com">Esri</a> · Esri, Vantor, Earthstar Geographics, and the GIS User Community'};
  T.ar.hd = "صور جوية عالية الدقة"; T.en.hd = "High resolution imagery";
  labels(); $("base").value = "hd"; setBase("hd");
});
async function nominatim(path) {
  const {geocoder} = await config;
  if (!geocoder) throw new Error("off");
  const url = geocoder + "/" + path + "&format=jsonv2&accept-language=" + lang;
  if (cache.has(url)) return cache.get(url);
  const wait = Math.max(0, next - Date.now()); next = Date.now() + wait + 1100;
  await new Promise(r => setTimeout(r, wait));
  const res = await fetch(url);
  if (!res.ok) throw new Error(res.status);
  const data = await res.json(); cache.set(url, data); return data;
}

async function elevation(lat, lon) {
  const n = 2 ** 12, rad = lat * Math.PI / 180;
  const x = (lon + 180) / 360 * n, y = (1 - Math.asinh(Math.tan(rad)) / Math.PI) / 2 * n;
  if (Math.abs(lat) > 85 || x >= n) return null;
  const at = await heights(Math.floor(x), Math.floor(y), 12);
  return Math.round(at(Math.floor(x % 1 * 256), Math.floor(y % 1 * 256)));
}

let latest = 0;
async function describe(lat, lon) {
  const id = ++latest; points.removeAll(); mark(lat, lon);
  $("info").textContent = t("loading");
  const [h, p] = await Promise.allSettled([elevation(lat, lon), nominatim(`reverse?lat=${lat}&lon=${lon}`)]);
  if (id !== latest) return;
  const b = BASES[$("base").value];
  $("info").textContent = [
    `${t("coords")}: ${lat.toFixed(6)}, ${lon.toFixed(6)}`,
    `${t("elev")}: ${h.status === "fulfilled" && h.value !== null ? h.value + " m" : t("na")}`,
    `${t("place")}: ${p.status === "rejected" ? t(p.reason.message === "off" ? "off" : "fail") : p.value.display_name || t("nopl")}`,
    `${t("res")}: ${b.res}`, t("note")].join("\n");
}

function goTo(lat, lon, height = 20000) {
  camera.flyTo({destination:C.Cartesian3.fromDegrees(lon, lat, height), duration:2});
  describe(lat, lon);
}

$("search").onsubmit = async e => {
  e.preventDefault();
  const q = $("q").value.trim(); if (!q) return;
  const m = q.match(/^(-?\d+(?:\.\d+)?)\s*[,،\s]\s*(-?\d+(?:\.\d+)?)$/);
  if (m && Math.abs(+m[1]) <= 90 && Math.abs(+m[2]) <= 180) return goTo(+m[1], +m[2]);
  const id = ++latest; $("info").textContent = t("loading");
  try {
    const found = await nominatim("search?limit=8&q=" + encodeURIComponent(q));
    if (id !== latest) return;
    $("info").textContent = found.length ? "" : t("none");
    for (const f of found) {
      const b = document.createElement("button"); b.textContent = f.display_name;
      b.onclick = () => goTo(+f.lat, +f.lon); $("info").append(b);
    }
  } catch (err) { if (id === latest) $("info").textContent = t(err.message === "off" ? "off" : "fail"); }
};

new C.ScreenSpaceEventHandler(scene.canvas).setInputAction(click => {
  const ray = camera.getPickRay(click.position);
  const hit = (scene.mode === C.SceneMode.SCENE3D && scene.globe.pick(ray, scene)) || camera.pickEllipsoid(click.position);
  if (!hit) return;
  const g = C.Cartographic.fromCartesian(hit), lat = C.Math.toDegrees(g.latitude), lon = C.Math.toDegrees(g.longitude);
  if (!measuring) return describe(lat, lon);
  measuring.push(g); mark(lat, lon);
  if (measuring.length === 2) {
    const km = new C.EllipsoidGeodesic(...measuring).surfaceDistance / 1000;
    $("info").textContent = `${t("dist")}: ${km.toFixed(2)} km`; measuring = null;
  }
}, C.ScreenSpaceEventType.LEFT_CLICK);

camera.moveEnd.addEventListener(() => {
  const b = BASES[$("base").value], ground = scene.globe.getHeight(camera.positionCartographic) || 0,
    metresPerPixel = (camera.positionCartographic.height - ground) / scene.canvas.clientHeight;
  warn(metresPerPixel < 156543 / 2 ** b.max ? "max" : "");
});
$("base").onchange = () => setBase($("base").value);
$("mode").onclick = () => scene.mode === C.SceneMode.SCENE3D ? scene.morphTo2D(1) : scene.morphTo3D(1);
$("measure").onclick = () => { latest++; points.removeAll(); measuring = []; $("info").textContent = t("pick"); scene.requestRender(); };
$("lang").onclick = () => { lang = lang === "ar" ? "en" : "ar"; localStorage.setItem("lang", lang); labels(); setBase($("base").value); $("info").textContent = ""; };
labels(); setBase("s2");
if (embed) {
  const rail = document.createElement("div"); rail.id = "rail";
  const step = f => () => { camera[f](camera.positionCartographic.height * .4); scene.requestRender(); };
  for (const [text, run] of [["3D", () => scene.morphTo3D(1)], ["2D", () => scene.morphTo2D(1)], ["+", step("zoomIn")], ["−", step("zoomOut")]]) {
    const b = document.createElement("button"); b.textContent = text; b.onclick = run; rail.append(b);
  }
  document.body.append(rail);
}
camera.setView({destination:C.Cartesian3.fromDegrees(15, 28, 14000000)});

// Region totals from the same backend and session. Points are area centres set by an admin.
(() => {
  const token = sessionStorage.getItem("token");
  const panel = document.createElement("details"); panel.id = "regions"; panel.open = !embed && !phone;
  document.body.append(panel);
  const labels = scene.primitives.add(new C.LabelCollection());
  let status = "", run = 0;
  const say = (ar, en) => lang === "ar" ? ar : en;
  const make = (tag, text) => { const e = document.createElement(tag); e.textContent = text; return e; };
  const line = r => `${r.region}: ${say("طلبات", "requests")} ${r.requests} · ${say("تخصيصات", "allocations")} ${r.allocations} · ${say("تسليمات", "delivered")} ${r.delivered}`;
  async function load() {
    const id = ++run, head = make("summary", say("المناطق", "Regions")), body = [head];
    const home = make("a", say("العودة إلى المنصة", "Back to platform")); home.href = "/"; body.push(home);
    if (!token) return panel.replaceChildren(...body, make("p", say("سجّل الدخول من المنصة لعرض بيانات المناطق.", "Sign in on the platform to see region data.")));
    const q = new URLSearchParams(), view = scene.camera.computeViewRectangle();
    if (view) for (const k of ["south", "west", "north", "east"]) q.set(k, C.Math.toDegrees(view[k]).toFixed(4));
    if (status) q.set("status", status);
    try {
      const res = await fetch("/api/v1/map_data?" + q, {headers: {Authorization: "Token " + token}});
      if (!res.ok) throw new Error();
      const data = await res.json();
      if (id !== run) return;
      const filter = document.createElement("select");
      filter.setAttribute("aria-label", say("حالة الطلب", "Request status"));
      for (const [v, ar, en] of [["", "كل الحالات", "All"], ["submitted", "قيد المراجعة", "Submitted"], ["approved", "مقبول", "Approved"], ["closed", "مغلق", "Closed"]]) {
        const o = make("option", say(ar, en)); o.value = v; filter.append(o);
      }
      filter.value = status; filter.onchange = () => { status = filter.value; load(); };
      body.push(filter);
      labels.removeAll(); points.removeById("links");
      for (const e of points.values.filter(e => e.id.startsWith("r:"))) points.remove(e);
      const hub = data.regions[0];
      for (const r of data.regions) {
        points.add({id:"r:" + r.region, position:C.Cartesian3.fromDegrees(r.longitude, r.latitude),
          point:{pixelSize:12, color:C.Color.fromCssColorString("#d6b46a"), outlineColor:C.Color.WHITE, outlineWidth:2}});
        if (r !== hub) points.add({id:"r:link:" + r.region, polyline:{positions:C.Cartesian3.fromDegreesArray([hub.longitude, hub.latitude, r.longitude, r.latitude]), width:2,
          material:C.Color.fromCssColorString("#7ea6ff")}});
        const at = C.Cartesian3.fromDegrees(r.longitude, r.latitude);
        labels.add({position: at, text: `${r.region}\n${r.requests}`, font: "bold 18px sans-serif", showBackground: true});
        const b = make("button", line(r));
        b.onclick = () => scene.camera.flyTo({destination: C.Cartesian3.fromDegrees(r.longitude, r.latitude, 60000)});
        body.push(b);
      }
      if (data.unlocated.length) body.push(make("strong", say("مناطق بلا إحداثيات", "Regions without coordinates")), ...data.unlocated.map(r => make("p", line(r))));
      if (!data.regions.length && !data.unlocated.length) body.push(make("p", say("لا توجد بيانات", "No data")));
      body.push(make("small", say("آخر تحديث: ", "Updated: ") + new Date().toLocaleTimeString()));
      panel.replaceChildren(...body); scene.requestRender();
    } catch {
      if (id === run) { labels.removeAll(); panel.replaceChildren(...body, make("p", say("تعذر تحديث البيانات", "Could not update"))); scene.requestRender(); }
    }
  }
  let pause; scene.camera.moveEnd.addEventListener(() => { clearTimeout(pause); pause = setTimeout(load, 800); });
  document.getElementById("lang").addEventListener("click", () => setTimeout(load));
  setInterval(() => { if (!document.hidden) load(); }, 30000);
  load();
})();

// Freeze diagnostics, only with /map?diag=1. Measures on the real device; sends nothing anywhere.
if (new URLSearchParams(location.search).has("diag")) (() => {
  const s = {touches:0, moves:0, frames:0, longest:0, lost:0, errors:[]};
  const box = document.createElement("pre"); box.id = "diag"; box.dir = "ltr";
  box.style.cssText = "position:fixed;z-index:9;top:110px;left:6px;right:6px;margin:0;padding:8px;background:#000d;color:#fff;font:12px monospace;white-space:pre-wrap;pointer-events:none";
  document.body.append(box);
  scene.canvas.addEventListener("pointerdown", () => s.touches++);
  scene.camera.changed.addEventListener(() => s.moves++); scene.camera.percentageChanged = .01;
  scene.postRender.addEventListener(() => s.frames++);
  scene.canvas.addEventListener("webglcontextlost", () => s.lost++);
  scene.renderError.addEventListener((_, e) => s.errors.push(String(e).slice(0, 120)));
  addEventListener("error", e => s.errors.push(String(e.message).slice(0, 120)));
  let last = performance.now();
  setInterval(() => {
    const now = performance.now(); s.longest = Math.max(s.longest, Math.round(now - last - 500)); last = now;
    box.textContent = `touches: ${s.touches}\ncamera moves: ${s.moves}\nframes: ${s.frames}\nworst stall ms: ${s.longest}\nWebGL lost: ${s.lost}\nerrors: ${s.errors.slice(-3).join(" | ") || "none"}`;
  }, 500);
})();
