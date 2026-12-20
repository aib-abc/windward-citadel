"""Low-overhead indexed static meshes. Coordinates in meters, Z up."""
import math
from math import sin,cos,pi,sqrt,hypot

def axes(a,b):
    x,y,z=(b[i]-a[i] for i in range(3)); d=hypot(x,y,z)
    if d<1e-8: return None,None
    s=hypot(x,y)
    if s<1e-8: return (1.,0.,0.),(0.,z/d,0.)
    return (-y/s,x/s,0.),(-x*z/(s*d),-y*z/(s*d),s/d)

class Mesh:
    def __init__(self):
        self.v=[]; self.f=[]; self.m=[]
        self.verts=self.v; self.faces=self.f; self.mats=self.m
    def face(self,points,mat):
        points=list(points); j=len(self.v)
        self.v.extend(points)
        self.f.append(tuple(range(j,j+len(points)))); self.m.append(mat)
    def block(self,pts,mat):
        j=len(self.v); self.v.extend(pts)
        self.f.extend(((j,j+3,j+2,j+1),(j+4,j+5,j+6,j+7),(j,j+1,j+5,j+4),(j+1,j+2,j+6,j+5),(j+2,j+3,j+7,j+6),(j+3,j,j+4,j+7)))
        self.m.extend([mat]*6)
    def box(self,center,size,mat):
        x,y,z=center; a,b,c=(abs(t)*.5 for t in size)
        self.block(((x-a,y-b,z-c),(x+a,y-b,z-c),(x+a,y+b,z-c),(x-a,y+b,z-c),
                    (x-a,y-b,z+c),(x+a,y-b,z+c),(x+a,y+b,z+c),(x-a,y+b,z+c)),mat)
    def beam(self,a,b,width,depth,mat):
        u,v=axes(a,b)
        if u is None: return
        du=[k*width*.5 for k in u]; dv=[k*depth*.5 for k in v]
        self.block([tuple(p[i]+s*du[i]+t*dv[i] for i in range(3)) for p in (a,b) for s,t in ((-1,-1),(1,-1),(1,1),(-1,1))],mat)
    def cyl(self,a,b,radius,mat,n=8,r2=None):
        u,v=axes(a,b)
        if u is None: return
        j=len(self.v)
        if r2 is None:r2=radius
        dirs=[tuple(cos(2*pi*k/n)*u[i]+sin(2*pi*k/n)*v[i] for i in range(3)) for k in range(n)]
        self.v.extend(tuple(p[i]+max(r,.0001)*d[i] for i in range(3)) for p,r in ((a,radius),(b,r2)) for d in dirs)
        self.f.append(tuple(range(j+n-1,j-1,-1))); self.f.append(tuple(range(j+n,j+n*2)))
        for k in range(n):
            t=j+(k+1)%n; self.f.append((j+k,t,t+n,j+k+n))
        self.m.extend([mat]*(n+2))
    def add(self,other,loc=(0,0,0),angle=0):
        j=len(self.v); x,y,z=loc; c,s=cos(angle),sin(angle)
        self.v.extend((x+u*c-v*s,y+u*s+v*c,z+w) for u,v,w in other.v)
        self.f.extend(tuple(j+i for i in f) for f in other.f); self.m.extend(other.m)
        return self

