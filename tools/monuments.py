"""Windward Citadel: the outer provinces.
Python 3 standard library, metres, right-handed Z up. Run from this checkout.
All forms are generated from measurements and profiles below. No downloaded assets.
"""
from pathlib import Path
from random import Random
from math import sin,cos,tau,pi,sqrt,atan2,hypot,radians
from functools import lru_cache
from array import array
import json,struct,sys
if __package__:
    from .geom import Mesh,axes
else:
    from geom import Mesh,axes

def pigment(s,kind='stone'):
    return [kind+':#'+h for h in s.split()]

LIME,IVORY,ASH,SHADOW,LINEN,CHALK,BRICK,DUNE= pigment('cbb798 eed9b0 9e907f 756961 f0c995 f5e5c5 9f5139 b8a288')
LIGHT,TEAL,DEEP,BRASS,GOLD,IRON,RUST=pigment('72ad9d 418882 296468 bf7937 f1bf59 39353a 955233','iron')
TILE,OXIDE,DARK,SLATE,JET,BLUE=pigment('bd4935 913421 4c352f 3c5262 233341 667c8c','roof')
WINE,HEM=pigment('a82721 ffd482','cloth')
INK,INDIGO,AMBER= pigment('24313d 316880 f0a337','glass')
S=(-1,1)

def point(a,r,z):return (r*cos(a),r*sin(a),z)

def round_at(m,x,y,profile,n=12):
    """A lathed solid with nested tiers. Each row specifies its top face."""
    lo,r=profile[0]
    for hi,d,c in profile[1:]:
        m.cyl((x,y,lo),(x,y,hi),r,c,n,d)
        lo,r=hi,d

def drum(m,x,y,lo,hi,r,mat,n=12,r2=None):
    m.cyl((x,y,lo),(x,y,hi),r,mat,n,r2)

def line(m,a,b,r,c,n=6):m.cyl(a,b,r,c,n)
def shifted(a,b):return tuple(u+v for u,v in zip(a,b))

def orbit(m,o,normal,r,w,depth,mat,n=44):
    """Heavy armillary hoop, rectangular section, extruded along plane normal."""
    u,v=axes((0,0,0),normal)
    mag=hypot(*normal)
    j=len(m.v)
    for i in range(n):
        t=i*tau/n
        for d,h in ((r-w,-depth),(r+w,-depth),(r+w,depth),(r-w,depth)):
            m.v.append(tuple(o[q]+normal[q]*h/mag+(u[q]*cos(t)+v[q]*sin(t))*d for q in range(3)))
    for i in range(n):
        a=j+4*i;b=j+4*((i+1)%n)
        for k in range(4):
            l=(k+1)%4
            m.f.append((a+k,b+k,b+l,a+l));m.m.append(mat)

def arch(m,x,y,s,r,w,depth,c,n=12,top=None):
    """Voussoirs spanning a true opening in the XZ plane."""
    def p(a,d,t):return (x+cos(a)*d,y+t,s+sin(a)*d)
    for i in range(n):
        a=pi*i/n;b=pi*(i+1)/n
        q=[p(a,r,-depth),p(a,r+w,-depth),p(b,r+w,-depth),p(b,r,-depth)]
        m.block(q[::-1]+[shifted(k,(0,2*depth,0)) for k in q[::-1]],c if i%2 else DUNE if c==LIME else c)
        if top is not None:
            q=[q[2],q[1],(q[1][0],y-depth,top),(q[2][0],y-depth,top)]
            m.block(q[::-1]+[shifted(k,(0,depth*2,0)) for k in q[::-1]],ASH)

def turret(m,x,y,z,r,h,tile=TILE,n=8,fin=True):
    """Capped tower including stone cornice, hanging machicolations and weather vane."""
    for a,b,k,mat in [(0,.97,1,LIME),(.72,.756,1.12,DUNE),(.92,.973,1.13,ASH),(.973,1,1.17,IVORY)]:
        drum(m,x,y,z+h*a,z+h*b,r*k,mat,n)
    for i in range(n):
        a=(i+.5)*tau/n
        r1=r*cos(pi/n)+.035
        def p(d,t):return (x+r1*cos(a)-d*r*sin(a),y+r1*sin(a)+d*r*cos(a),z+h*t)
        m.face([p(-.153,.78),p(.153,.78),p(.153,.888),p(0,.919),p(-.153,.888)],INK)
    q=z+h
    round_at(m,x,y,[(q,r*1.26),(q+.19*r,r*1.16,DARK),(q+.54*r,.84*r,tile),
                    (q+2.65*r,.071*r,tile)],n)
    if fin:
        drum(m,x,y,q+2.56*r,q+2.87*r,.107*r,BRASS,6)
        drum(m,x,y,q+2.87*r,q+3.76*r,.059*r,GOLD,6,.009*r)

def flags(m,x,y,z,w,h):
    line(m,(x-w*.65,y,z),(x+w*.65,y,z),w*.048,BRASS)
    def p(t,f):
        return (x+t*w+f**2*w*.134,y-w*(.056*cos(t*9+f*2)+f*.24),z-f*h*(1-.46*abs(t)))
    for a,b,c in [(-.5,-.44,HEM),(-.44,-.052,WINE),(-.052,.052,HEM),(.052,.44,WINE),(.44,.5,HEM)]:
        for i in range(5):
            m.face([p(a,i/5),p(a,(i+1)/5),p(b,(i+1)/5),p(b,i/5)],c)
    for s in S:
        m.beam((x,y-.12*w,z-.23*h),(x+s*w*.33,y-.134*w,z-.37*h),.09*w,.08*w,HEM)
        m.beam((x,y-.164*w,z-.54*h),(x+s*w*.33,y-.134*w,z-.37*h),.09*w,.08*w,HEM)

def hall(m,x,y,z,w,d,h,tile=TILE,wall=LIME,rows=2):
    m.box((x,y,z+h*.5),(w,d,h),wall)
    m.box((x,y,z+h),(w+1.44,d+1.61,1.33),DARK)
    top=z+h
    peak=top+min(w*.49,d*.72)
    for s in S:
        a=(x+(w*.5+.71)*s,y-(d*.5+.83)*s,top+.6)
        b=(a[0],y+(d*.5+.83)*s,top+.6)
        c=(x-(w*.5+.71)*s,b[1],top+.6)
        p=(x,y+.305*d*s,peak);q=(x,y-.305*d*s,peak)
        m.face([a,b,p,q],tile);m.face([b,c,p],OXIDE if tile==TILE else tile)
    m.beam(p,q,1.31,1.52,DARK)
    for j in range(rows):
        z0=z+h*(.81-(.66/rows)*j)
        m.box((x,y,z0-h*.094),(w+.427,d+.428,max(.56,h*.018)),ASH)
        for s in S:
            for k in range(5):
                a=x+w*(k-2)/5
                b=y+s*(d*.5+.07)
                m.face([(a+w*u,b,z0+v*h*.25/rows) for u,v in ((-.046,0),(.046,0),(.046,.8),(0,1),(-.046,.8))][::-s],INK)

def platform(m,r,h,n=16):
    """Battered walls with a crenellated parapet."""
    round_at(m,0,0,[(-22,r*1.15),(h-9,r,ASH),(h-4,r+3,DUNE),(h,r+3,LIME)],n)
    drum(m,0,0,h,h+2,r+3.45,IVORY,n)
    for i in range(n):
        a=tau*i/n
        m.beam(point(a,r*1.135,-10),point(a,r+.7,h-4),r*.068,6.4,SHADOW)
        for f in [0,.5]:
            t=tau*(i+f)/n
            m.box(point(t,r+.5,h+3.7),(5.2,5.2,3.9),LIME)
    return h+2

def settlement(m,r,h,seed,num):
    rng=Random(seed)
    for i in range(num):
        a=tau*(i+.075)/num
        small=Mesh()
        w=r*tau/num*rng.uniform(.66,.81)
        hall(small,0,0,0,w,w*rng.uniform(.55,1.),w*rng.uniform(.64,1.42),rng.choice([TILE,OXIDE,TILE,SLATE]),rng.choice([ASH,IVORY,DUNE,LIME]))
        m.add(small,point(a,r,h),a+pi/2)

def north():
    m=Mesh()
    h=platform(m,126,42,20)
    settlement(m,97,h,101,17)
    for s in S:
        turret(m,73*s,-33,h,12,112,TEAL)
        turret(m,59*s,62,h,11,87,TILE)
    round_at(m,0,0,[(h,72),(72,61,DUNE),(76,64,IVORY),(80,61,BRICK),
                    (141,45,LIME),(147,47,DARK),(152,47,LINEN),(159,41,ASH),
                    (221,38,IVORY),(224,43,BRASS),(231,43,TEAL),(234,49,DARK),
                    (243,49,ASH),(246,50,IVORY)],16)
    for i in range(16):
        a=tau*i/16
        for zz,zz2,r1,r2,w,c in [(h,88,71,64,5,DUNE),(88,156,64,45,4,ASH),(156,225,45,40,3.4,IVORY),(225,238,40,48,4,SHADOW)]:
            m.beam(point(a,r1,zz),point(a,r2,zz2),w,w*1.32,c)
        if i%2:
            line(m,point(a,62,89),point(a,49,131),1.71,INK)
            turret(m,56*cos(a),56*sin(a),106,4.8,36,DEEP,6,False)
        else:
            # The eight dark slots in the upper gallery.
            t=a+pi/16
            m.face([point(t+d,r,z) for d,r,z in [(-.094,40.38,164),(.094,40.38,164),(.094,38.48,208),(0,38.27,214),(-.094,38.48,208)]],INDIGO)
    for i in range(24):
        a=i*tau/24
        line(m,point(a,42,246),point(a,42,265),1.52,IVORY,8)
        m.box(point(a,42,263),(4.11,4.11,4.),DUNE)
    drum(m,0,0,245.92,265,31,DEEP,24)
    drum(m,0,0,264.8,270,46.8,BRASS,24)
    drum(m,0,0,270,275,51,TEAL,24)
    for i in range(4):
        b=Mesh()
        line(b,(0,-39,190),(0,-45,190),26.75,DARK,32)
        line(b,(0,-45,190),(0,-45.6,190),24.71,TEAL,32)
        orbit(b,(0,-46,190),(0,1,0),23,1.02,.6,GOLD,32)
        orbit(b,(0,-46,190),(0,1,0),16,.71,.4,BRASS,32)
        for k in range(12):
            a=tau*k/12
            b.beam((cos(a)*17,-46.5,190+17*sin(a)),(cos(a)*22,-46.5,190+22*sin(a)),1.61,1.35,IVORY)
        for j,t in enumerate([1.08,2.71]):
            length=20-j*6
            b.beam((0,-47,190),(length*cos(t),-47,190+length*sin(t)),1.44,2.22,GOLD)
        line(b,(0,-47.07,190),(0,-48.3,190),2.546,GOLD,8)
        flags(b,0,-60,138,16,51)
        m.add(b,angle=i*pi/2)
    # A pair of stone cradles and bronze journals frame the inclined astrolabe.
    for s in S:
        m.beam((s*38,0,270),(s*76,0,345),12,18,ASH)
        m.beam((s*46,0,273),(s*83,0,332),8.3,9.6,LINEN)
        for t in S:
            m.beam((s*24,32*t,271),(s*70,0,341),5.42,6.3,BRASS)
        line(m,(s*68,0,351),(s*85,0,351),11,DEEP,12)
        line(m,(s*86,0,351),(s*91,0,351),7.73,GOLD,12)
        line(m,(s*80,0,350),(s*90,0,351),9.45,BRASS,12)
    o=(0,0,351)
    for norm,r,w,d,c in [((0,-1,0),70,3,3.5,TEAL),((0,-1,0),74,.94,1.1,GOLD),((0,-1,0),65,.9,1.1,GOLD),((1,.17,.34),59,2.,2.58,BRASS),((-.33,.24,1),62,2.67,3.71,GOLD),((.68,.88,.263),54,1.51,2.,LIGHT)]:
        orbit(m,o,norm,r,w,d,c,52)
    line(m,(-20,0,278),(20,0,424),3.1,BRASS,8)
    line(m,(19,0,420),(23,0,436),6.6,GOLD,8)
    for i in range(32):
        a=tau*i/32
        m.beam((66*cos(a),-4.,351+66*sin(a)),(73*cos(a),-4.,351+73*sin(a)),1.1,1.48,GOLD)
        if i%4==0:
            p=(70*cos(a),-5,351+70*sin(a))
            line(m,p,(p[0],-10,p[2]),4.3,BRASS,8)
    for i in range(12):
        a,b=(i-6)*pi/12,(i-5)*pi/12
        m.cyl((0,0,351+21*sin(a)),(0,0,351+21*sin(b)),max(.5,21*cos(a)),[GOLD,BRASS,GOLD][i%3],24,max(.5,21*cos(b)))
    return m


def east():
    m=Mesh()
    h=platform(m,172,64,24)
    settlement(m,145,h,408,23)
    h=platform(m,113,126,16)
    settlement(m,89,h,95,15)
    for i in range(8):
        t=tau*i/8
        turret(m,112*cos(t),112*sin(t),64,12,94 if i%2 else 118,SLATE if i%3 else TILE)
    for i in range(4):
        p=Mesh()
        hall(p,0,-56,125,47,28,89,TILE,LIME,5)
        for s in S:
            turret(p,s*35,-51,108,13.16,rngh(s,i),DEEP if i%2 else TILE)
            p.beam((s*13,-61,173),(s*17,-102,132),6,9,ASH)
        flags(p,0,-71,203,15,46)
        m.add(p,angle=i*pi/2)
    for s in S:
        for t in S:
            turret(m,31*s,31*t,130,14.17,160+11*s+6*t,TEAL,10)
    hall(m,0,0,127,66,78,163,SLATE,IVORY,8)
    turret(m,0,0,282,21,51,DEEP,10)
    return m

def rngh(s,i):return 117+16*s+6*i

def south():
    m=Mesh()
    h=platform(m,157,59,20)
    settlement(m,129,h,73,20)
    for s in S:
        hall(m,s*64,14,h,72,92,77,SLATE,IVORY,4)
        for t in S:
            turret(m,s*83,21+t*43,61,13,126,TEAL,10)
        x=s*55
        hall(m,x,-79,h,34,38,157,OXIDE,LIME,6)
        turret(m,x,-79,184,17,82,DEEP,10,False)
        for t in S:turret(m,x+t*14,-91,189,5.2,43,TEAL,8)
        flags(m,x,-99.6,199,17,68)
    hall(m,0,0,h,85,185,112,TILE,LIME,5)
    for i in range(4):
        q=Mesh()
        for s in S:
            q.box((s*32,-81,106),(6.3,32,108),ASH)
            turret(q,s*32,-94,145,4.4,39,TILE,6)
        m.add(q,angle=pi*i/2)
    drum(m,0,13,137,210,57,DUNE,32)
    drum(m,0,13,202,213,60,IVORY,32)
    drum(m,0,13,213,252,51,INK,32)
    for i in range(24):
        a=tau*i/24
        x,y=54*cos(a),13+54*sin(a)
        drum(m,x,y,213,251,2.4,LIME,7)
        m.box((x,y,249),(6,6,4),LINEN)
    drum(m,0,13,251,258,60,BRASS,32)
    # Copper dome, gold radial ribs, open lantern.
    for i in range(9):
        a=i*pi/20;b=(i+1)*pi/20
        z=258+62*sin(a);d=258+62*sin(b)
        drum(m,0,13,z,d,57*cos(a),TEAL if i%3 else DEEP,32,57*cos(b))
        for j in range(16):
            t=j*pi/8
            m.beam(shifted(point(t,57*cos(a)+.7,z),(0,13,0)),shifted(point(t,57*cos(b)+.7,d),(0,13,0)),1.27,1.52,GOLD)
    turret(m,0,13,318,9,20,BRASS,10,False)
    line(m,(0,13,355),(0,13,387),1.38,GOLD,8)
    orbit(m,(0,13,374),(0,-1,0),8.1,1,.63,GOLD,20)
    # Tall entrance with recessed doors and a rose.
    m.box((0,-97,120),(62,9,121),IVORY)
    m.box((0,-102,90),(34,3,59),DARK)
    line(m,(0,-100,112),(0,-104,112),17,DARK,20)
    arch(m,0,-104,112,17.14,4,1.1,LIME,18)
    line(m,(0,-102,154),(0,-105,154),22,INK,36)
    orbit(m,(0,-105,154),(0,-1,0),22,2.4,1.6,BRASS,36)
    for i in range(12):
        a=tau*i/12
        m.beam((0,-105.5,154),(22*cos(a),-105.5,154+22*sin(a)),1.18,1.57,GOLD)
        x,z=13*cos(a+pi/12),154+13*sin(a+pi/12)
        line(m,(x,-105,z),(x,-106,z),2.8,INDIGO if i%2 else WINE,8)
    line(m,(0,-104,154),(0,-107,154),4.81,GOLD,8)
    return m

def channel(m,n,w,z,d):
    """Arcade supporting a recessed channel for the western waterworks."""
    for k in range(n+1):
        x=(k-n*.5)*w
        m.box((x,0,(d+z)*.5),(w*.223,w*.52,d-z),ASH)
        m.box((x,0,z+1),(w*.31,w*.58,3),IVORY)
        m.box((x,0,d-w*.48),(w*.31,w*.59,w*.061),LIME)
        for s in S:
            m.beam((x,w*.23*s,z),(x,w*.2*s,d-w*.46),w*.093,w*.174,DUNE)
        if k<n:
            arch(m,x+w/2,0,d-w*.48,w*.393,w*.058,w*.26,LIME,10,d)
            for s in S:
                m.box((x+w/2,s*(w*.26+.38),d-1.3),(w,.95,2.8),IVORY)
    m.box((0,0,d+1),(n*w+w*.24,w*.65,2),DUNE)

def west():
    m=Mesh()
    channel(m,12,73,-19,131)
    channel(m,24,36.5,133,178)
    m.box((0,0,180.3),(876,17,.8),'water:#45878c')
    for s in S:
        m.box((0,s*10,182.3),(876,3,5.4),LIME)
        turret(m,438*s,0,-16,29,217,SLATE,10)
        turret(m,221*s,0,-16,18,206,TEAL,8)
        for k in range(12):m.box((s*36.5*(k+.5),-9,187),(4,4,9),IVORY)
    for s in S:
        turret(m,73*s,0,-18,19,256,SLATE)
        hall(m,s*73,0,41,36,63,145,TILE,LIME,5)
        flags(m,s*73,-33,142,16,65)
    hall(m,0,0,186,92,47,42,TILE,IVORY,2)
    # Exposed wheel and giant siphon, backed by the open arches.
    p=(0,-32,94)
    for r,w,c in [(71,4,DEEP),(68,1,GOLD),(62,1,BRASS),(41,1.4,DARK)]:
        orbit(m,p,(0,-1,0),r,w,6 if c==DEEP else 7.4,c,52)
    line(m,(0,0,94),(0,-46,94),13,TEAL,16)
    line(m,(0,-46,94),(0,-50,94),7.32,GOLD,12)
    for i in range(32):
        a=tau*i/32
        v=(70*cos(a),-32,94+70*sin(a))
        if i%2==0:m.beam(p,v,5,3,BRASS)
        m.beam((v[0],-43,v[2]),(v[0],-21,v[2]),7.3,4.2,DARK)
        line(m,(v[0],-43,v[2]),(v[0],-45,v[2]),1.87,GOLD)
    for x in [-76,76]:
        m.beam((x,-26,-15),(0,-32,92),8.1,11.2,ASH)
    return m

def outpost(seed):
    m=Mesh()
    rng=Random(seed)
    r=rng.uniform(57,90)
    h=platform(m,r,57.3,12)
    settlement(m,r*.75,h,seed+19,11)
    color=rng.choice([TILE,TEAL,SLATE])
    turret(m,0,0,h,r*.275,rng.uniform(84,158),color,10)
    for i in range(5):
        a=i*tau/5
        turret(m,r*.56*cos(a),r*.56*sin(a),h,r*.115,rng.uniform(48,97),TILE if i%2 else color,8,False)
    if seed%3==1:
        for s in S:
            turret(m,s*.354*r,.18*r,h,.115*r,163,DEEP,8)
        hall(m,0,0,h,r*.85,r*.3,146,SLATE,LIME,6)
        line(m,(-r*.41,.18*r,h+149),(r*.41,.18*r,h+149),2.,GOLD)
    elif seed%3==0:
        drum(m,0,0,h+76,h+96,.36*r,DEEP,12)
        for i in range(8):
            a=i*tau/8
            m.beam(point(a,.23*r,h+43),point(a,.33*r,h+78),4,4,LINEN)
        flags(m,0,-.38*r,h+94,18,43)
    return m


def ridge():
    rng=Random(83342)
    m=Mesh()
    woods=pigment('65804c 597547 6a8257 587249','leaf')
    slate=pigment('879596 717e83 81929a 7e8a8b 637881')
    snow=pigment('edede4 d7dfe0 cbd3d4 f9f2e5')
    bed=pigment('859451 738447 899453 779155','leaf')
    # The apron descends under the existing turf at r=490 m.
    layers=[(386,-9,0,woods),(441,-6,0,bed),(459,-4,0,bed),(478,-1,.9,bed),
            (530,4,1.9,bed),(627,7,5,woods),(742,11,9,woods),(847,9,11,woods),
            (937,18,19,woods),(1040,24,29,woods),(1150,70,48,woods),(1250,140,77,woods),
            (1414,181,105,slate),(1530,97,62,slate),(1760,62,21,woods),
            (1970,219,114,slate),(2082,331,187,slate),(2186,460,201,slate),
            (2330,381,162,slate),(2500,274,124,slate),(2770,462,119,slate),(2940,225,118,slate)]
    prev=None;n=217
    for j,(dist,h,w,pal) in enumerate(layers):
        row=[]
        for i in range(n):
            a=(i+.17*sin(j*.9)+rng.uniform(-.119,.119))*tau/n
            amp=.51*cos(7*a+j*.107)+.36*sin(13*a)+.25*cos(22*a+.41*j)+.13*sin(45*a+j*.81)
            height=h+w*(amp+rng.uniform(-.19,.19))
            r=dist+w*rng.uniform(-.209,.209)
            row.append(point(a,r,height))
        if prev:
            for k in range(n):
                for q in [(prev[k-1],row[k-1],row[k]),(prev[k-1],row[k],prev[k])]:
                    dye=snow if min(v[2] for v in q)>rng.uniform(345,422) else pal
                    m.face(q,rng.choice(dye))
        prev=row
    return m

def grove(hills):
    """Conifer copses scattered exactly on slopes, leaving the farmland untouched."""
    trees=Mesh()
    rng=Random(138)
    for f in hills.f:
        p,q,t=tuple(hills.v[j] for j in f)
        x,y,z=p
        if hypot(x,y)<530 or hypot(x,y)>1440 or z>203:continue
        if .33*cos(x*.023)+.27*sin(y*.032)+rng.random()<1.01:continue
        u=rng.uniform(.24,.47);v=rng.uniform(.1,.38)
        for i in range(rng.randint(2,6)):
            k=u+rng.uniform(-.13,.13);l=v+rng.uniform(-.08,.08)
            X,Y,Z=(p[j]*(1-k-l)+q[j]*k+t[j]*l for j in range(3))
            size=rng.uniform(9,29)
            drum(trees,X,Y,Z-2,Z+.62*size,.033*size,DARK,4)
            for a,b,r in [(.18,.79,.28),(.39,1,.20)]:
                drum(trees,X,Y,Z+a*size,Z+b*size,r*size,
                    rng.choice(['leaf:#345745','leaf:#4a664d','leaf:#395946','leaf:#435b40']),5,.07)
    return trees

def elevated_road(p,q,n):
    """Walkable viaduct stretching between two fortress terraces."""
    m=Mesh()
    d=hypot(q[0]-p[0],q[1]-p[1])-88
    w=d/n
    z=57.
    for i in range(n+1):
        x=w*(i-n*.5)
        m.box((x,0,17.),(w*.23,15,72),ASH)
        m.box((x,0,z-w*.43),(w*.29,16,2.54),IVORY)
        if i>0 and i<n and i%3==0:turret(m,x,0,18.,10.,64,OXIDE if i%2 else SLATE)
    for i in range(n):
        x=w*(i+.5-n*.5)
        arch(m,x,0,z-.43*w,.391*w,.062*w,7.5,LIME,10,z+.87*w*.05)
        for s in S:m.box((x,s*7.76,z+.5),(w,1.36,6),IVORY)
    m.box((0,0,z+2.5),(d,15,1.8),DUNE)
    angle=atan2(q[1]-p[1],q[0]-p[0])
    center=((p[0]+q[0])*.5,(p[1]+q[1])*.5,0)
    return Mesh().add(m,center,angle)

def remove_internal_faces(m):
    # At a shared interface two opposite caps occupy the same polygon.
    # Drop both. Keep one surface if two outward faces coincide.
    keep={};drop=set()
    verts=[tuple(round(q,5) for q in p) for p in m.v]
    for i,f in enumerate(m.f):
        ring=[verts[j] for j in f];a=ring.index(min(ring))
        orient=ring[a-1]<ring[(a+1)%len(ring)]
        key=tuple(sorted(ring))
        if key in keep:
            j,other=keep[key]
            drop.add(i)
            if other!=orient:drop.add(j)
        else:keep[key]=i,orient
    m.f[:]=[face for i,face in enumerate(m.f) if i not in drop]
    m.m[:]=[c for i,c in enumerate(m.m) if i not in drop]
    return m

def build():
    result={'外环 · 远山与冰峰':ridge()}
    result['冷杉林 · 山麓']=grove(result['外环 · 远山与冰峰'])
    def emit(label,m,x,y):
        result[label]=Mesh().add(m,(x,y,0),-atan2(x,y))
    emit('北境 · 金轮观星台',north(),116,705)
    emit('东境 · 云顶石城',east(),685,100)
    emit('南境 · 辰星大殿',south(),-110,-702)
    emit('西境 · 双层拱渠',west(),-685,80)
    sites=[]
    for j,(deg,d) in enumerate([(36,833),(57,860),(122,899),(143,700),(212,871),(240,984),(325,918),(345,781)]):
        x,y=d*sin(radians(deg)),d*cos(radians(deg))
        sites.append((x,y))
        emit('远郊 · 山城 %02d'%(j+1),outpost(945+j),x,y)
    result['西北 · 虹桥']=elevated_road(sites[6],sites[7],6)
    result['东南 · 双城长桥']=elevated_road(sites[2],sites[3],7)
    result['西南 · 松岭石桥']=elevated_road(sites[4],sites[5],9)
    if __package__:
        from .suburbs import country
    else:
        from suburbs import country
    result.update(country(result['外环 · 远山与冰峰']))
    return {label:remove_internal_faces(m) for label,m in result.items()}

@lru_cache(maxsize=None)
def linear(code):
    def convert(c):
        a=int(c,16)/255
        return round((a/12.92 if a<.04045 else ((a+.055)/1.055)**2.4)*65535)
    return tuple(convert(code[i:i+2]) for i in (0,2,4))+(65535,)

def glb(meshes,dest):
    """A glTF 2 binary, indexed positions and 16-bit linear vertex colours."""
    doc={'asset':{'version':'2.0','generator':'Windward Citadel / aib-abc'},'scene':0,
         'scenes':[{'name':'远境巨构','nodes':[]}],'nodes':[],'meshes':[],'materials':[],
         'buffers':[],'bufferViews':[],'accessors':[]}
    buf=bytearray()
    def add(table,value):
        doc[table].append(value)
        return len(doc[table])-1
    def accessor(data,kind,n,extra=None):
        if sys.byteorder!='little':data.byteswap()
        dtype={'f':5126,'I':5125,'H':5123}[data.typecode]
        idx=add('bufferViews',dict(buffer=0,byteOffset=len(buf),byteLength=len(data)*data.itemsize,
                                   target=34963 if kind=='SCALAR' else 34962))
        buf.extend(data.tobytes());buf.extend(b'\0'*(-len(buf)%4))
        return add('accessors',dict(bufferView=idx,componentType=dtype,count=len(data)//n,type=kind,**(extra or {})))
    materials={}
    for k,n,a,b in [('diffuse','石砌与瓦面',0.,.85),('iron','铜饰',.48,.46),('glass','窗与琉璃',.12,.28),('water','渠水',.06,.23)]:
        materials[k]=add('materials',dict(name=n,doubleSided=True,pbrMetallicRoughness=dict(metallicFactor=a,roughnessFactor=b,baseColorFactor=[1.,1.,1.,1.])))
    total=0
    for name,m in meshes.items():
        pools={}
        for face,mat in zip(m.f,m.m):
            kind,color=mat.split(':#')
            material=materials.get(kind,materials['diffuse'])
            if material not in pools:
                pools[material]=({},array('f'),array('H'),[])
            seen,pos,colors,tri=pools[material]
            ids=[]
            for i in face:
                key=(i,color)
                if key not in seen:
                    seen[key]=len(seen)
                    x,y,z=m.v[i]
                    pos.extend((x,z,-y));colors.extend(linear(color))
                ids.append(seen[key])
            for j in range(1,len(ids)-1):tri.extend((ids[0],ids[j],ids[j+1]))
        primitives=[]
        count=0
        for mat,(seen,pos,colors,tri) in pools.items():
            bounds=dict(min=[min(pos[i::3]) for i in range(3)],max=[max(pos[i::3]) for i in range(3)])
            attrs=dict(POSITION=accessor(pos,'VEC3',3,bounds),COLOR_0=accessor(colors,'VEC4',4,dict(normalized=True)))
            idx=accessor(array('H' if len(seen)<65535 else 'I',tri),'SCALAR',1)
            primitives.append(dict(attributes=attrs,indices=idx,material=mat,mode=4))
            count+=len(tri)//3
        print(name,count,'triangles')
        total+=count
        mesh=add('meshes',dict(name=name,primitives=primitives))
        node=add('nodes',dict(name=name,mesh=mesh,matrix=[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1]))
        doc['scenes'][0]['nodes'].append(node)
    doc['buffers']=[dict(byteLength=len(buf))]
    content=json.dumps(doc,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode()
    content+=b' '*(-len(content)%4)
    length=28+len(content)+len(buf)
    dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open('wb') as out:
        out.write(struct.pack('<4sIII4s',b'glTF',2,length,len(content),b'JSON'));out.write(content)
        out.write(struct.pack('<I4s',len(buf),b'BIN\0'));out.write(buf)
    print('Total',total,'triangles in',len(meshes),'nodes,',length,'bytes')

if __name__=='__main__':
    glb(build(),Path(__file__).resolve().parent.parent/'web'/'assets'/'monuments.glb')

