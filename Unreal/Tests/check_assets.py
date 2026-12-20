"""Offline self-test. Does not import unreal, launch processes or write content."""
import ast
import json
import math
from pathlib import Path
import sys

PROJECT = Path(__file__).resolve().parents[1]
SCRIPT = PROJECT / 'Content' / 'Python'
sys.path.insert(0, str(SCRIPT))
from windward_scene import ASSETS, INPUTS, City, cm, decompose, triangle_chunks


def test_matrix(matrix):
    location, forward, up, scale = decompose(matrix)
    right = tuple(up[i-2]*forward[i-1]-up[i-1]*forward[i-2] for i in range(3))
    axes = (forward, right, up)
    for p in ((1, 0, 0), (0, 1, 0), (0, 0, 1)):
        expected = cm([sum(matrix[4*k+r]*v for k,v in enumerate((*p, 1))) for r in range(3)])
        actual = [location[r]+sum(a[r]*v*s for a,v,s in zip(axes,cm(p),scale)) for r in range(3)]
        if any(not math.isclose(a,b,rel_tol=1.e-6,abs_tol=.05) for a,b in zip(expected, actual)):
            raise ValueError("Transform mismatch, expected %r got %r" % (expected, actual))


def test_scene(filename):
    scene = City(ASSETS / filename)
    counts = {}
    for i,j,p in scene.parts():
        pos, colors, idx = scene.buffers(p)
        assert len(pos) == len(colors) > 0
        assert all(math.isfinite(x) for v in pos for x in v)
        assert all(math.isfinite(x) for v in colors for x in v)
        count = 0
        for v,c in triangle_chunks(pos,colors,idx):
            assert len(v) == len(c) and len(v)%3 == 0
            count += len(v)//3
        assert count > 0 and count*3 == len(idx)
        counts.setdefault(i,[]).append(count)
    nodes,actors,triangles = 0,0,0
    for group,label,i,world in scene.placements():
        test_matrix(world)
        nodes += 1
        actors += len(counts[i])
        triangles += sum(counts[i])
    assert nodes > 0 and triangles > 0
    print(filename,dict(nodes=nodes,assets=sum(map(len,counts.values())),actors=actors,
                        triangles=triangles))


if __name__ == "__main__":
    project=json.loads((PROJECT/"WindwardCitadel.uproject").read_text(encoding="utf-8-sig"))
    assert project["EngineAssociation"] == "5.6"
    for filename in SCRIPT.glob("*.py"):
        tree=ast.parse(filename.read_text(encoding="utf-8-sig"),filename=filename.name)
        if filename.name == 'build_city.py':
            shots=next(ast.literal_eval(node.value) for node in ast.walk(tree)
                       if isinstance(node,ast.Assign) and getattr(node.targets[0],"id","")=="shots")
            assert len({shot[0] for shot in shots})==len(shots)==14
            assert all(p!=q and 0<fov<180 for label,p,q,fov in shots)
    for source in INPUTS:
        test_scene(source)
    print('Passed offline data/transform and script syntax checks. Unreal Editor was not run.')
