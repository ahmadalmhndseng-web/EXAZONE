"""OSM (Overpass, (c) OpenStreetMap contributors, ODbL) -> data/geo.json in local metres.
Routes: Dijkstra over the real motorway/trunk/primary/secondary network."""
import json, math, glob, heapq
LAT0, LON0 = 33.32, 44.39
KX = 111320 * math.cos(math.radians(LAT0)); KY = 110540
def xy(lat, lon): return ((lon - LON0) * KX, -(lat - LAT0) * KY)   # x east, y south (screen-like)

DISTRICTS = [  # (ar, en, osm node id) - chosen from data/places.json
 ("الكرادة", "Al-Karrada", 11524635571), ("المنصور", "Al-Mansour", 12044401997), ("الأعظمية", "Al-Adhamiyah", 12044401998),
 ("الجادرية", "Al-Jadriya", 12044401990), ("زيونة", "Zayouna", 12044401988), ("الشعب", "Al-Shaab", 12044401994),
 ("الدورة", "Al-Dora", 11527328498), ("الكاظمية", "Al-Kadhimiya", 12044401993), ("البياع", "Al-Bayaa", 11527301039),
 ("العامرية", "Al-Amiriya", 12044401992), ("الغزالية", "Al-Ghazaliya", 12044401989), ("السيدية", "Al-Saydiya", 12044401995)]
UNI_NODE = 6437874509   # "كلية آشور الجامعة / Ashur University College" - needs client confirmation

places = {e["id"]: e for e in json.load(open("data/places.json"))["elements"]}
uni = next(e for e in json.load(open("data/uni.json"))["elements"] if e["id"] == UNI_NODE)

ways = {}
for f in sorted(glob.glob("data/roads_*.json")):
    for e in json.load(open(f))["elements"]:
        if e["type"] == "way" and "geometry" in e: ways[e["id"]] = e
print("road ways", len(ways))

# graph
adj = {}; coord = {}
def key(p): return (round(p["lat"], 7), round(p["lon"], 7))
for w in ways.values():
    g = w["geometry"]; oneway = w.get("tags", {}).get("oneway") == "yes"
    for a, b in zip(g, g[1:]):
        ka, kb = key(a), key(b); coord[ka] = xy(*ka); coord[kb] = xy(*kb)
        d = math.dist(coord[ka], coord[kb])
        cls = w["tags"].get("highway", "")
        cost = d * {"motorway": .8, "trunk": .85, "primary": .95, "secondary": 1.05}.get(cls, 1.1)
        adj.setdefault(ka, []).append((kb, cost))
        adj.setdefault(kb, []).append((ka, cost))       # ignore oneway: it is an illustration of reach, not navigation
# largest connected component
seen = {}; comp = 0; sizes = {}
for s in adj:
    if s in seen: continue
    comp += 1; st = [s]; seen[s] = comp; n = 0
    while st:
        u = st.pop(); n += 1
        for v, _ in adj[u]:
            if v not in seen: seen[v] = comp; st.append(v)
    sizes[comp] = n
main = max(sizes, key=sizes.get); print("components", comp, "main size", sizes[main])
nodes_main = [k for k in adj if seen[k] == main]
def nearest(p):
    q = xy(*p); return min(nodes_main, key=lambda k: (coord[k][0] - q[0]) ** 2 + (coord[k][1] - q[1]) ** 2)
def dijkstra(src):
    dist = {src: 0}; prev = {}; h = [(0, src)]
    while h:
        d, u = heapq.heappop(h)
        if d > dist[u]: continue
        for v, c in adj[u]:
            nd = d + c
            if nd < dist.get(v, 1e18): dist[v] = nd; prev[v] = u; heapq.heappush(h, (nd, v))
    return dist, prev
U = nearest((uni["lat"], uni["lon"]))
dist, prev = dijkstra(U)
def simplify(pts, eps=12):
    if len(pts) < 3: return pts
    a, b = pts[0], pts[-1]; dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy) or 1
    dmax, idx = 0, 0
    for i in range(1, len(pts) - 1):
        d = abs(dy * pts[i][0] - dx * pts[i][1] + b[0] * a[1] - b[1] * a[0]) / L
        if d > dmax: dmax, idx = d, i
    if dmax > eps: return simplify(pts[:idx + 1], eps)[:-1] + simplify(pts[idx:], eps)
    return [a, b]
out = {"origin": [LAT0, LON0], "source": "OpenStreetMap contributors (ODbL), Overpass API, fetched 2026-12-17",
       "university": {"name_ar": "جامعة آشور", "osm_name": uni["tags"].get("name"), "osm_id": UNI_NODE, "lat": uni["lat"], "lon": uni["lon"],
                      "xy": xy(uni["lat"], uni["lon"]), "verified_by_client": False},
       "districts": [], "routes": [], "roads": [], "rivers": []}
for ar, en, nid in DISTRICTS:
    p = places[nid]; s = nearest((p["lat"], p["lon"]))
    path = [s]
    while path[-1] != U: path.append(prev[path[-1]])
    pts = [xy(*p) for p in [(p["lat"], p["lon"])]] + [coord[k] for k in path] + [out["university"]["xy"]]
    pts = simplify(pts, 6)
    L = sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
    out["districts"].append({"ar": ar, "en": en, "osm_id": nid, "lat": p["lat"], "lon": p["lon"], "xy": xy(p["lat"], p["lon"])})
    out["routes"].append({"from": ar, "length_m": round(L), "pts": [[round(x, 1), round(y, 1)] for x, y in pts]})
    print(f"{en:14s} route {L/1000:5.1f} km  ({len(pts)} pts)")
for w in ways.values():
    t = w["tags"]; pts = simplify([xy(g["lat"], g["lon"]) for g in w["geometry"]], 8)
    out["roads"].append({"cls": t.get("highway"), "bridge": t.get("bridge") == "yes", "name": t.get("name"), "pts": [[round(x, 1), round(y, 1)] for x, y in pts]})
for e in json.load(open("data/river.json"))["elements"]:
    if e["type"] == "way" and "geometry" in e and e.get("tags", {}).get("waterway") == "river":
        nm = e["tags"].get("name:en") or e["tags"].get("name") or ""
        if "Tigris" in nm or "دجلة" in nm or "Diyala" in nm:
            out["rivers"].append({"name": nm, "pts": [[round(x, 1), round(y, 1)] for x, y in simplify([xy(g["lat"], g["lon"]) for g in e["geometry"]], 10)]})
json.dump(out, open("data/geo.json", "w"), ensure_ascii=False)
print("roads", len(out["roads"]), "rivers", len(out["rivers"]))
