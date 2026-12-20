"""Constrained glTF 2 reader for the included city. Static node poses only.
No extensions, external resources, network calls or third-party Python modules.
"""
from pathlib import Path
import json
import math
import struct

PROJECT = Path(__file__).resolve().parents[2]
ASSETS = PROJECT.parent / "web" / "assets"
INPUTS = ("city.glb", "monuments.glb")
IDENTITY = (1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1)
COMPONENTS = {5126: "f", 5121:"B", 5123:"H", 5125:"I"}
DIMS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}

# Unreal axes are north, east, up. World matrices are column-major.
def ue(v):
    return (-v[2],v[0],v[1])

def cm(v):
    return tuple(k*100. for k in ue(v))

def mul(a,b):
    return [sum(a[4*k+r]*b[4*c+k] for k in range(4)) for c in range(4) for r in range(4)]

def matrix(node):
    if "matrix" in node:
        return node["matrix"]
    x,y,z,w = node.get("rotation",(0,0,0,1))
    sx,sy,sz = node.get("scale",(1,1,1))
    return [(1-2*y*y-2*z*z)*sx,(2*x*y+2*w*z)*sx,(2*x*z-2*w*y)*sx,0,
            (2*x*y-2*w*z)*sy,(1-2*x*x-2*z*z)*sy,(2*y*z+2*w*x)*sy,0,
            (2*x*z+2*w*y)*sz,(2*y*z-2*w*x)*sz,(1-2*x*x-2*y*y)*sz,0,
            *node.get("translation",(0,0,0)),1]

def decompose(m):
    """B M B^-1 into location, unit forward and up, signed actor scale."""
    axes = [ue([-x for x in m[8:11]]),ue(m[:3]),ue(m[4:7])]
    scales = [math.hypot(*a) for a in axes]
    if min(scales)<1.e-8:
        raise ValueError("Singular node transform")
    a,b,c=axes
    if sum(a[i]*(b[i-2]*c[i-1]-b[i-1]*c[i-2]) for i in range(3))<0:
        scales[1]*=-1
    forward,right,up = [tuple(t/s for t in v) for v,s in zip(axes,scales)]
    for i,j in [(0,1),(1,2),(0,2)]:
        if abs(sum(x*y for x,y in zip(axes[i],axes[j]))/(scales[i]*scales[j])) > .0005:
            raise ValueError("Cannot represent a sheared node with one Unreal transform")
    return cm(m[12:15]),forward,up,tuple(scales)

class City:
    def __init__(self,path):
        self.path=Path(path)
        with self.path.open('rb') as f:
            magic,v,n,metadata,t=struct.unpack('<4sIII4s',f.read(20))
            if magic!=b'glTF' or v!=2 or t!=b'JSON' or self.path.stat().st_size!=n:
                raise ValueError('Missing or invalid GLB 2 file: '+self.path.name)
            self.doc=json.loads(f.read(metadata))
            size,t=struct.unpack('<I4s',f.read(8))
            if t!=b'BIN\0' or f.tell()+size!=n:
                raise ValueError('Expected a single BIN chunk')
            self.buf=memoryview(f.read(size))
        if self.doc.get('extensionsRequired'):
            raise ValueError('Use the original uncompressed assets')

    def rows(self, i):
        r=self.doc['accessors'][i]
        if 'sparse' in r:raise ValueError('Sparse accessor unsupported')
        view=self.doc['bufferViews'][r['bufferView']]
        fmt=struct.Struct('<'+str(DIMS[r['type']])+COMPONENTS[r['componentType']])
        off=r.get('byteOffset',0)
        stride=view.get('byteStride',fmt.size)
        start=view.get('byteOffset',0)+off
        count=r['count']
        if view.get('buffer',0)!=0 or stride<fmt.size or min(start,count,off)<0 or off+(count-1)*stride+fmt.size>view['byteLength']:
            raise ValueError('Invalid buffer view')
        if stride==fmt.size:
            return fmt.iter_unpack(self.buf[start:start+stride*count])
        return (fmt.unpack_from(self.buf,start+j*stride) for j in range(count))

    def parts(self):
        for i,m in enumerate(self.doc['meshes']):
            for j,p in enumerate(m['primitives']):
                if p.get('mode',4)!=4:
                    raise ValueError('Expected independent triangles')
                yield i,j,p

    def placements(self):
        def walk(i,parent,folder,stack):
            if i in stack:raise ValueError('Circular scene graph')
            node=self.doc['nodes'][i]
            world=mul(parent,matrix(node))
            tag=node.get('name','Item_'+str(i))
            if 'mesh' in node:
                yield folder or 'Scene',tag,node['mesh'],world
            for child in node.get('children',[]):
                yield from walk(child,world,folder or tag,stack+(i,))
        scene=self.doc['scenes'][self.doc.get('scene',0)]
        for i in scene['nodes']:
            yield from walk(i,IDENTITY,'',())

    def material(self,p):
        m=self.doc['materials'][p['material']] if 'material' in p else {}
        pbr=m.get('pbrMetallicRoughness',{})
        return (pbr.get('metallicFactor',0.),pbr.get('roughnessFactor',.87),
                max(m.get('emissiveFactor',[0,0,0])),pbr.get('baseColorFactor',[1,1,1,1]))

    def buffers(self,p):
        a=p['attributes']
        pos=[cm(v) for v in self.rows(a['POSITION'])]
        base=self.material(p)[3]
        if 'COLOR_0' in a:
            key=a['COLOR_0']
            spec=self.doc['accessors'][key]
            factor={5121:255.,5123:65535.,5126:1.}[spec['componentType']] if spec.get('normalized') else 1.
            x,y,z=[c/factor for c in base[:3]]
            colors=[(c[0]*x,c[1]*y,c[2]*z,1.) for c in self.rows(key)]
        else:
            colors=[tuple(base)]*len(pos)
        if len(colors)!=len(pos):raise ValueError('Color count mismatch')
        idx=[x[0] for x in self.rows(p['indices'])] if 'indices' in p else list(range(len(pos)))
        if len(idx)%3 or not idx or min(idx)<0 or max(idx)>=len(pos):
            raise ValueError('Invalid triangles')
        return pos,colors,idx

def triangle_chunks(pos,colors,idx,limit=8192):
    # FBX-like split corners keep disconnected masonry and hard edges independent.
    # The basis flip already changes counterclockwise glTF to Unreal's winding.
    for i in range(0,len(idx),limit*3):
        ids=idx[i:i+limit*3]
        yield [pos[k] for k in ids],[colors[k] for k in ids]

