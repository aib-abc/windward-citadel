"""Join the two Windward Citadel GLBs and add the web tour as one camera.

Uses the Python 3.9+ standard library. The inputs are the indexed, untextured
meshes in this project. No engine dependency and no external asset references.
"""
import ast
import json
import math
from pathlib import Path
import re
import struct


ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
OUTPUT = ROOT / "release" / "WindwardCitadel-World.glb"
FPS, DURATION = 24, 4
TOUR = "00 · 环城巡游"


def read_glb(path):
    with path.open("rb") as f:
        magic, version, total, length, kind = struct.unpack("<4sIII4s", f.read(20))
        if (magic, version, kind) != (b"glTF", 2, b"JSON") or total != path.stat().st_size:
            raise ValueError("Invalid GLB header")
        doc = json.loads(f.read(length))
        size, kind = struct.unpack("<I4s", f.read(8))
        if (kind != b"BIN\0" or f.tell() + size != total or size % 4
                or doc["buffers"] != [{"byteLength": size}]):
            raise ValueError("Expected a single, aligned GLB BIN chunk")
        buf = bytearray(size)
        if f.readinto(buf) != size:
            raise ValueError("Incomplete buffer")
    return doc, buf


def append_landscape(doc, buf, outer, data):
    """Relocate all references in the static outer scene, leaving city indices intact."""
    if set(outer) - {"asset", "scene", "scenes", "nodes", "meshes", "materials",
                     "accessors", "buffers", "bufferViews"}:
        raise ValueError("Unexpected external dependencies in the outer scene")
    offsets = {key: len(doc[key]) for key in ("nodes", "meshes", "materials",
                                               "accessors", "bufferViews")}
    for view in outer["bufferViews"]:
        view["byteOffset"] = view.get("byteOffset", 0) + len(buf)
    for a in outer["accessors"]:
        a["bufferView"] += offsets["bufferViews"]
    for mesh in outer["meshes"]:
        for p in mesh["primitives"]:
            p["material"] += offsets["materials"]
            p["indices"] += offsets["accessors"]
            p["attributes"] = {k: i + offsets["accessors"] for k, i in p["attributes"].items()}
    for node in outer["nodes"]:
        if "mesh" in node:
            node["mesh"] += offsets["meshes"]
        if "children" in node:
            node["children"] = [k + offsets["nodes"] for k in node["children"]]
    for key in offsets:
        doc[key].extend(outer[key])
    buf.extend(data)
    layer = outer["scenes"][outer["scene"]]
    doc["scenes"][doc["scene"]]["nodes"].append(len(doc["nodes"]))
    doc["nodes"].append({"name": layer["name"],
                         "children": [k + offsets["nodes"] for k in layer["nodes"]]})


def read_shots():
    js = (WEB / "world.js").read_text(encoding="utf-8-sig")
    match = re.search(r"const\s+shots\s*=\s*(\[.*?\])\s*;", js, flags=re.S)
    if not match:
        raise ValueError("Missing web tour")
    # JavaScript numbers such as -.72 are also valid Python literals.
    shots = ast.literal_eval(match.group(1))
    if len(shots) * DURATION != 48:
        raise ValueError("The two animation durations differ")
    return shots


def sample(shot, u):
    _, a, b, c, d, _, _ = shot
    k = .65 * u + .35 * u * u * (3 - 2 * u)
    x, y, z = [p + k * (q - p) for p, q in zip(a, b)]
    dx, dy, dz = [p + k * (q - p) - t for p, q, t in zip(c, d, (x, y, z))]
    # Web map axes east, north, up -> glTF X, -Z, Y.
    # A glTF camera looks down local -Z. Match the web camera's YXZ order.
    pitch = math.atan2(dz, math.hypot(dx, dy))
    yaw = -math.atan2(dx, dy)
    sx, cx = math.sin(pitch / 2), math.cos(pitch / 2)
    sy, cy = math.sin(yaw / 2), math.cos(yaw / 2)
    return (x, z, -y), (cy * sx, sy * cx, -sy * sx, cy * cx)


def track_data(doc, buf, values, kind):
    fmt = struct.Struct("<" + {"SCALAR": "f", "VEC3": "3f", "VEC4": "4f"}[kind])
    start = len(buf)
    for row in values:
        buf.extend(fmt.pack(*row))
    spec = {"bufferView": len(doc["bufferViews"]), "type": kind,
            "componentType": 5126, "count": len(values)}
    if kind == "SCALAR":
        spec.update(min=values[0], max=values[-1])
    doc["bufferViews"].append({"buffer": 0, "byteOffset": start,
                               "byteLength": len(buf) - start})
    doc["accessors"].append(spec)
    return len(doc["accessors"]) - 1


def add_tour(doc, buf):
    animation, = doc["animations"]
    shots = read_shots()
    frames = FPS * DURATION
    times, positions, rotations = [], [], []
    for frame in range(len(shots) * frames + 1):
        i = min(frame // frames, len(shots) - 1)
        p, q = sample(shots[i], (frame - i * frames) / frames)
        if rotations and sum(a * b for a, b in zip(rotations[-1], q)) < 0:
            q = tuple(-x for x in q)
        times.append((frame / FPS,))
        positions.append(p)
        rotations.append(q)
    # Core glTF camera lenses are static. Preserve the web-only zoom and
    # lighting cues for editors, without requiring KHR_animation_pointer.
    cues = [{"start": i * DURATION, "timeOfDay": ("day", "sunset", "night")[shot[0]],
             "verticalFovDegrees": shot[-2:]} for i, shot in enumerate(shots)]
    camera = {"name": TOUR, "type": "perspective",
              "perspective": {"aspectRatio": 16 / 9, "yfov": math.radians(54),
                              "znear": .106, "zfar": 4100}}
    index = len(doc["nodes"])
    node = {"name": TOUR, "camera": len(doc["cameras"]), "translation": positions[0],
            "rotation": rotations[0], "extras": {"fps": FPS, "webShots": cues}}
    doc["nodes"].append(node)
    doc["cameras"].append(camera)
    doc["scenes"][doc["scene"]]["nodes"].insert(0, index)
    clock = track_data(doc, buf, times, "SCALAR")
    for path, kind, track in (("translation", "VEC3", positions), ("rotation", "VEC4", rotations)):
        output = track_data(doc, buf, track, kind)
        animation["channels"].append({"sampler": len(animation["samplers"]),
                                      "target": {"node": index, "path": path}})
        # STEP at the native frame rate prevents fly-throughs at the hard cuts.
        animation["samplers"].append({"input": clock, "output": output, "interpolation": "STEP"})


def main():
    doc, buf = read_glb(WEB / "assets" / "city.glb")
    append_landscape(doc, buf, *read_glb(WEB / "assets" / "monuments.glb"))
    add_tour(doc, buf)
    doc["asset"]["generator"] = "Windward Citadel / aib-abc"
    doc["buffers"][0]["byteLength"] = len(buf)
    meta = json.dumps(doc, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")
    meta += b" " * (-len(meta) % 4)
    total = 28 + len(meta) + len(buf)
    OUTPUT.parent.mkdir(exist_ok=True, parents=True)
    with OUTPUT.open("wb") as f:
        f.write(struct.pack("<4sIII4s", b"glTF", 2, total, len(meta), b"JSON"))
        f.write(meta)
        f.write(struct.pack("<I4s", len(buf), b"BIN\0"))
        f.write(buf)
    print(OUTPUT.name, total, "bytes,", len(doc["cameras"]), "cameras")


if __name__ == "__main__":
    main()
