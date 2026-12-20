"""Market roads, patchwork grain fields and farming villages in the outer bailey.
All dimensions are metres, headings clockwise from north.
"""
from math import sin, cos, pi, tau, radians, degrees, atan2, hypot, floor, ceil
from random import Random
from collections import defaultdict
if __package__:
    from . import monuments as art
else:
    import monuments as art

Mesh = art.Mesh
PLASTER = art.pigment('ead2a6 f5dfb1 c99c75 d9ad80 e2d3bc eebc83')
TILES = art.pigment('b64227 9a3520 ca5531 b44d2b db683a a34329', 'roof')
TIMBER, WOOD, OAK = art.pigment('483129 865237 6b4231', 'timber')
LEAVES = art.pigment('385936 4b6b38 567239 688140 739347 476431 527237', 'leaf')
GRAIN = [art.pigment(row, 'leaf') for row in (
    'a67f32 e2b049 ebbe59', 'b28a34 edc559 f1ce69', '956a2b d39939 dda543',
    '5e702b 99ac46 a8b74d', '435626 748c35 799741', '50642c 8da148 99ac53',
    '42622a 618737 6f9340', '7e7432 c1b745 cfc359', '6e532f a47743 b18350')]
GRAVEL, RUT, CROWN = art.pigment('c79d68 a77b4e d6b27d')


class Surface:
    """Project onto the actual 180-sided city skirt and the apron of the outer hills.

    The north-only terrain of valley.py begins at y=185, |x| <= 260.
    The parcels below leave that rectangle entirely free.
    """
    def __init__(self, hills):
        self.cells = defaultdict(list)
        for f in hills.f:
            a,b,c = [hills.v[i] for i in f]
            if min(hypot(*p[:2]) for p in (a,b,c)) > 705:
                continue
            x,y,z = a
            u,v,h = (b[i]-a[i] for i in range(3))
            s,t,k = (c[i]-a[i] for i in range(3))
            det = u*t-v*s
            for i in range(floor(min(x,b[0],c[0])/22), floor(max(x,b[0],c[0])/22)+1):
                for j in range(floor(min(y,b[1],c[1])/22), floor(max(y,b[1],c[1])/22)+1):
                    self.cells[i,j].append((x,y,z,u,v,h,s,t,k,det))

    def __call__(self, x, y):
        half = pi/180
        r = hypot(x,y)*cos(atan2(y,x)%(half*2)-half)/cos(half)
        if r < 265:
            z = -.33-(r-228)*.55/37
        elif r < 335:
            z = -.88-(r-265)*.57/70
        elif r <= 490:
            z = -1.45-(r-335)*3.39/155
        else:
            z = -100
        if r >= 436:
            for X,Y,Z,u,v,h,s,t,k,d in self.cells[floor(x/22),floor(y/22)]:
                a = ((x-X)*t-(y-Y)*s)/d
                b = ((y-Y)*u-(x-X)*v)/d
                if min(a,b,1-a-b) >= -1e-7:
                    z = max(z,Z+a*h+b*k)
        if z < -10:
            raise ValueError('Road outside landscape')
        return z


def layout(angle, radius):
    """Winding tracks share boundaries with the irregular farm parcels."""
    a = radians(angle)
    r = radius + 6*sin(7*a+.006*radius) + 2.6*cos(16*a-.027*radius)
    bend = (1.16*sin(.029*radius+4*a)+.53*cos(.051*radius-5*a))
    # Continue through the western aqueduct under the first arch.
    a += radians(bend*min(1,max(0,(520-radius)/90)))
    spread = min(1,max(0,(r-340)/116))
    if angle < 74:
        a -= radians((74-angle)*.82*spread)
    elif angle > 286:
        a += radians((angle-286)*.82*spread)
    return r*sin(a), r*cos(a)


def quad(m,a,b,c,d,mat):
    m.f.append((a,b,c,d))
    m.m.append(mat)


def road(m,ground,coords,width,lift):
    """A crowned gravel street with twin wheel tracks, projected edge to edge."""
    for i,(x,y) in enumerate(coords):
        x1,y1 = coords[max(0,i-1)]
        x2,y2 = coords[min(i+1,len(coords)-1)]
        t = atan2(y2-y1,x2-x1)
        start = len(m.v)
        for w in (-1,-.57,-.37,.37,.57,1):
            u,v = x-w*width*sin(t), y+w*width*cos(t)
            m.v.append((u,v,ground(u,v)+lift+.034*(1-abs(w))))
        # Sink the gravel shoulders into the terrain even at the steep foothills.
        for edge in (start,start+5):
            u,v,h = m.v[edge]
            m.v.append((u,v,h-.41))
        if i:
            for j,c in enumerate((GRAVEL,RUT,CROWN,RUT,GRAVEL)):
                l = start+j
                quad(m,l-8,l,l+1,l-7,c)
            quad(m,start,start-8,start-2,start+6,RUT)
            quad(m,start-3,start+5,start+7,start-1,RUT)


def crown(m,x,y,z,r,h,mat,n=5):
    """Low-poly leafy crown, also used on pollarded hedgerows."""
    start = len(m.v)
    for f,k in ((.19,.78),(.54,1.),(.83,.7)):
        for j in range(n):
            a = j*tau/n+.71*f+x*.38
            m.v.append((x+k*r*cos(a),y+k*r*sin(a),z+f*h))
    m.v.extend([(x,y,z),(x+.1*r,y,z+h)])
    end = start+3*n
    for i in range(n):
        a,b = start+i,start+(i+1)%n
        quad(m,a,b,b+n,a+n,mat)
        quad(m,a+n,b+n,b+n*2,a+n*2,mat)
        m.f.extend(((end,b,a),(end+1,a+n*2,b+n*2)))
        m.m.extend([mat,mat])


def tree(m,ground,rng,x,y):
    z = ground(x,y)
    h = rng.uniform(5.6,12.4)
    width = h*rng.uniform(.11,.183) if rng.random()<.54 else rng.uniform(2.,3.3)
    art.drum(m,x,y,z-.45,z+h*.48,.24,WOOD,4,.14)
    crown(m,x,y,z+h*.145,width,h*.855,rng.choice(LEAVES))


def hedge(m,ground,rng,coords):
    for i,(x,y) in enumerate(coords):
        x1,y1 = coords[max(0,i-1)]
        x2,y2 = coords[min(i+1,len(coords)-1)]
        a = atan2(y2-y1,x2-x1)
        z = ground(x,y)
        h = rng.uniform(1.23,2.35)
        w = rng.uniform(.85,1.48)
        j = len(m.v)
        for f,t in ((-1,-.38),(-.84,.71),(-.23,1),(.67,.88),(1,-.38)):
            m.v.append((x-sin(a)*f*w,y+cos(a)*f*w,z+t*h))
        if i:
            mat = rng.choice(LEAVES[:4])
            for k in range(j,j+4):
                quad(m,k-5,k,k+1,k-4,mat)
        if rng.random()<.153:
            tree(m,ground,rng,x,y)


def field(m,ground,rng,l,r,b,t):
    """Alternating furrows, raised beds and drop edges. Adjacent strips share vertices."""
    shadow,base,light = rng.choice(GRAIN)
    h = rng.uniform(.31,.58)
    w = radians(r-l)*(t+b)*.5
    flip = rng.random()<.37
    n = round((t-b if flip else w)/rng.uniform(3.15,4.8))
    steps = ceil((w if flip else t-b)/10)
    row = 2*n+1
    for i in range(steps+1):
        j = len(m.v)
        for k in range(row):
            u,v = k/(2*n), i/steps
            if flip:
                u,v = 1-v,u
            x,y = layout(l+(r-l)*u,b+(t-b)*v)
            z = ground(x,y)+h-(.126 if k%2==0 else 0)
            m.v.append((x,y,z))
        if i:
            for k in range(row-1):
                quad(m,prev+k,prev+k+1,j+k+1,j+k,light if k%2 else base)
        if i in (0,steps):
            # The crosswise skirts follow the ridgeline of each planted strip.
            p = len(m.v)
            m.v.extend((x,y,z-h-.28) for x,y,z in m.v[j:j+row])
            for k in range(row-1):
                quad(m,j+k,j+k+1,p+k+1,p+k,shadow)
        if i:
            for k in (j,j+row-1):
                v = len(m.v)
                m.v.extend((x,y,z-h-.28) for x,y,z in (m.v[k],m.v[prev+k-j]))
                quad(m,prev+k-j,k,v,v+1,shadow)
        prev = j


def cottage(rng):
    """Gable-end timber braces, stone foundations, double pitched tiles and chimney."""
    m = Mesh()
    w,d = rng.uniform(4.1,5.8),rng.uniform(3.1,4.05)
    h = rng.choice((4.2,5.7,6.6,7.1))
    top = h+d*rng.uniform(.77,1.16)
    mat,tile = rng.choice(PLASTER),rng.choice(TILES)
    m.box((0,0,(h-.65)/2),(w*2,d*2,h+.65),mat)
    m.box((0,0,.03),(w*2+.26,d*2+.24,1.49),art.ASH)
    m.box((0,0,h-.15),(w*2+.6,d*2+.6,.34),TIMBER)
    m.box((0,0,h-2.56),(w*2+.14,d*2+.14,.19),OAK)
    for s in (-1,1):
        a = w*s
        m.face([(a,-s*d,h-.11),(a,s*d,h-.11),(a,0,top)],mat)
        m.beam((a,0,h-.3),(a,0,top),.22,.24,OAK)
        for side in (-1,1):
            m.beam((a,0,top),(a,(d+.46)*side,h-.34),.26,.26,TIMBER)
            m.box((a+.045*s,d*.54*side,h-1.46),(.13,.94,1.34),art.INK)
        m.face([(-s*(w+.39),s*(d+.49),h-.41),
                (-s*(w+.39),0,top+.12),(s*(w+.39),0,top+.12),
                (s*(w+.39),s*(d+.49),h-.41)],tile)
        for u in (-.68,0,.68):
            x,y = u*w,s*(d+.049)
            m.face([(x+v,y,h-1.51+k) for v,k in
                    ((-.59,-.76),(.59,-.76),(.59,.76),(-.59,.76))][::-s],art.INK)
        if h>5.5:
            m.box((0,s*(d+.023),1.56),(1.61,.18,2.98),OAK)
    m.beam((-w-.48,0,top+.11),(w+.48,0,top+.11),.31,.29,art.OXIDE)
    if rng.random()<.82:
        p = w*rng.choice((-.59,.66))
        m.box((p,.96,top-.43),(.81,.92,3.01),art.BRICK)
        m.box((p,.96,top+1.14),(1.08,1.09,.28),art.LIME)
    return m


def hamlet(houses,trees,streets,ground,rng,a,b,t):
    coords = [layout(a,d) for d in range(b,t+1,2)]
    road(streets,ground,coords,2.81,.075)
    n = int((t-b-10)/15)
    bell = rng.randrange(n)
    for i in range(n):
        r = b+12+(t-b-24)*i/(n-1)
        x,y = layout(a,r)
        u,v = layout(a,r+1)
        direction = atan2(v-y,u-x)
        for s in (-1,1):
            lateral = s*rng.uniform(9.1,11.4)
            p,q = x-lateral*sin(direction),y+lateral*cos(direction)
            z = ground(p,q)
            if s>0 and i==bell:
                art.turret(houses,p,q,z-.56,3.44,rng.uniform(13,19),
                           rng.choice([art.TILE,art.DEEP,art.SLATE]),8)
            else:
                houses.add(cottage(rng),(p,q,z),direction+rng.uniform(-.071,.071))
            for d in (17,21):
                if rng.random()<.87:
                    tree(trees,ground,rng,x-s*d*sin(direction),y+s*d*cos(direction))


def country(hills):
    ground = Surface(hills)
    rng = Random(41302)
    trees,farms,streets,houses = (Mesh() for i in range(4))
    # Each of the three avenues runs into the base of a distinct landmark.
    avenues = {81.7:512,188.9:549,279.7:694}
    edges = [56,68,81.7,91,104,113,125,135,148,161,175,188.9,199,210,223,
             236,245,256,267,279.7,292,304]
    radii = [242,310,390,456]
    villages = {(1,1),(2,0),(4,2),(6,1),(9,0),(10,2),(11,1),
                (13,2),(15,0),(16,1),(18,2),(19,1)}
    for a,end in avenues.items():
        coords = [layout(a,d) for d in range(241,439,2)]
        coords.extend(layout(a,d) for d in range(439,end+1))
        road(streets,ground,coords,4.61,.16)
        for d in range(248,end-12,11):
            if min(abs(d-310),abs(d-390)) < 9:
                continue
            for s in (-1,1):
                if rng.random()<.83:
                    x,y = layout(a+s*degrees(8.7/d),d+rng.uniform(-1.,1.))
                    tree(trees,ground,rng,x,y)
    for radius in radii[1:3]:
        coords = [layout(edges[0]+i*(edges[-1]-edges[0])/540,radius) for i in range(541)]
        road(streets,ground,coords,3.02,.116)
    for i,(a,b) in enumerate(zip(edges,edges[1:])):
        for j,(lo,hi) in enumerate(zip(radii,radii[1:])):
            if (i,j) in villages:
                hamlet(houses,trees,streets,ground,rng,(a+b)/2,lo,hi)
                continue
            l = a+degrees((7 if a in avenues else 2.6)/lo)
            r = b-degrees((7 if b in avenues else 2.6)/lo)
            field(farms,ground,rng,l,r,lo+5.22,hi-5.22)
            if a not in avenues and rng.random()<.81:
                hedge(trees,ground,rng,[layout(a,d) for d in range(lo+6,hi-5,4)])
            if rng.random()<.68:
                count = ceil(radians(r-l)*hi/4)
                hedge(trees,ground,rng,[layout(l+(r-l)*k/count,hi-4.72)
                                       for k in range(count+1)])
    return {'郊野 · 金麦与青田':farms, '郊野 · 榆篱与白杨':trees,
            '郊野 · 驿道与车辙':streets, '郊野 · 十二村镇':houses}
