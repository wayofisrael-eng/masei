import sys, json, osmium
src, out = sys.argv[1], sys.argv[2]
n = 0
with open(out, "w") as f:
    fp = osmium.FileProcessor(src).with_locations().with_filter(osmium.filter.KeyFilter("highway"))
    for o in fp:
        if not o.is_way(): continue
        try:
            coords = [[round(nd.lon, 6), round(nd.lat, 6)] for nd in o.nodes if nd.location.valid()]
        except Exception:
            continue
        if len(coords) < 2: continue
        f.write(json.dumps({"type": "Feature", "properties": {"kind": o.tags.get("highway"), "name": o.tags.get("name", "")}, "geometry": {"type": "LineString", "coordinates": coords}}, ensure_ascii=False) + "\n")
        n += 1
print("ways", n)
