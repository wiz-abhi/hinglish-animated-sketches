"""Small story objects. (x,y) is a contact/grip, not the object's center."""
from .paper import INK,tint

def draw_prop(c,x,y,design,tilt=0.,scale=1):
    kind=design.get("kind","box")
    k=float(design.get("size",52))/52*scale
    col=design.get("color","#b55a4a");shade=tint(col,"#292333",.28);light=tint(col,"#fff2c9",.55)
    # Sheared upper/lower extremities suggest torque/swing without a spinning overlay.
    def p(a,b):return (x+(a+b*tilt)*k,y+b*k)
    def poly(points,col,edge=INK,w=1.8):c.poly([p(*v) for v in points],col,edge,w*k)
    def line(points,col=INK,w=2):c.l([p(*v) for v in points],col,w*k)
    def el(a,b,rx,ry,col,edge=None,w=2):
        xx,yy=p(a,b);c.el(xx,yy,rx*k,ry*k,col,edge,w*k)
    if kind=="bag":
        # Two loops read clearly on phone; held by the crown of the front loop.
        poly([(-26,19),(22,18),(28,61),(19,68),(-22,66),(-30,59)],col)
        poly([(15,22),(22,18),(28,61),(19,68),(16,60)],shade)
        line([(-17,22),(-14,7),(-9,1),(-3,-1),(4,0),(10,6),(14,21)],INK,4)
        line([(-17,22),(-14,7),(-9,1),(-3,-1),(4,0),(10,6),(14,21)],light,1.7)
        line([(-8,20),(-7,7),(0,2),(7,6),(11,20)],shade,2)
        line([(-24,26),(16,25)],light,1.5);line([(-20,58),(12,60)],shade,1.3)
        # A small stitched leaf appliqué; not text or branding.
        poly([(-7,48),(-8,39),(0,33),(7,31),(4,40)],light,shade,1)
        line([(-10,50),(3,36)],shade,1.2)
    elif kind=="stone":
        # A sil-batta is a rough scored grinding slab with a separate
        # rounded stone roller, not a lidded serving dish.
        top=tint(col,"#d0c9b9",.26)
        poly([(-30,-5),(-25,-16),(21,-22),(30,-14),(28,-5),(31,6),(23,12),(-27,14),(-32,8)],shade)
        poly([(-30,-5),(-25,-16),(21,-22),(30,-14),(29,-10),(24,-2),(-26,4),(-32,0)],top)
        line([(-26,4),(-24,11),(21,10)],tint(col,"#ece2cf",.25),.8)
        # Etched grinding channels follow the perspective of the stone.
        for i in range(8):
            xa=-23+i*6
            line([(xa,-14-i*.7),(xa-3,-5-i*.7),(xa-4,1-i*.7)],shade,.85)
        for yy in (-4,-7,-10,-13):
            line([(-26,yy),(25,yy-6)],tint(col,"#262b33",.37),.65)
        # Green chutney ground into uneven surface; tiny leaves and seeds.
        poly([(-24,-11),(-17,-12),(-11,-10),(-14,-5),(-10,-3),(-18,0),(-24,-2)],"#687c46",None)
        for xx,yy in [(-21,-9),(-16,-7),(-19,-3),(-13,-5)]:
            el(xx,yy,.8,1.1,"#d8cd8b")
        # The heavy cylindrical roller crosses a corner and projects clearly.
        poly([(-4,-1),(-8,-5),(-7,-10),(21,-34),(26,-35),(30,-31),(29,-25),(1,1)],col)
        poly([(-7,-10),(21,-34),(26,-35),(28,-33),(1,-8)],tint(col,"#d1cbbf",.35),None)
        line([(-4,-1),(1,1),(29,-25)],shade,1.5)
        el(-4,-5,4.8,5.3,tint(col,"#272d32",.45),INK,1.5)
        el(-4.5,-5.7,2.6,3.1,col)
        for xx,yy in [(6,-13),(14,-19),(21,-25),(3,-6),(17,-19),(25,-30)]:
            el(xx,yy,.9,.9,shade)
        # Granular chips on the slab thickness expose its rock character.
        for xx,yy in [(-22,8),(-18,10),(-12,9),(-5,6),(5,7),(12,9),(19,4),(27,5)]:
            el(xx,yy,.85,1.2,top)
    elif kind in ("book","card","ticket","envelope"):
        h=19 if kind=="book" else 14
        poly([(-25,-h),(22,-h-2),(26,h-2),(-22,h+2)],col)
        if kind=="book":
            poly([(-25,-h),(-19,-h),(-16,h+1),(-22,h+2)],shade)
            line([(-13,h-2),(21,h-4)],light,2)
        elif kind=="envelope":line([(-24,-h+1),(1,4),(22,-h-1)],shade,1.6)
        elif kind=="ticket":
            for yy in (-9,-3,3,9):line([(11,yy),(11,yy+2)],shade,1)
        else:
            poly([(-23,-h+5),(23,-h+3),(24,-h+8),(-23,-h+10)],shade,None)
            el(-13,5,4,3,light)
        if design.get("mark"):
            px,py=p(-8,-6);c.txt(px,py,str(design["mark"])[:3],10*k,INK)
    elif kind=="phone":
        poly([(-12,-22),(9,-24),(14,-18),(15,21),(-9,24),(-14,17)],col)
        poly([(-10,-17),(8,-19),(10,14),(-8,17)],"#9ebcba",None)
        el(1,18,1.4,1.4,light)
    elif kind=="cup":
        poly([(-18,-11),(18,-10),(14,14),(8,20),(-9,19),(-16,13)],col)
        el(0,-11,18,4,light,INK,1.5)
        el(0,-11,14,2.2,"#788045")
        line([(-11,-2),(-8,11)],light,2)
    elif kind=="key":
        el(-12,-3,9,8,col,INK);el(-13,-4,3,3,light)
        poly([(-6,-5),(22,-6),(24,-1),(19,0),(18,7),(13,7),(13,1),(-6,2)],col)
    elif kind=="stamp":
        poly([(-21,6),(20,5),(22,14),(-21,14)],col)
        poly([(-8,7),(-5,-1),(-10,-8),(-6,-15),(5,-15),(9,-10),(5,0),(9,6)],shade)
    else:
        poly([(-23,-14),(12,-22),(26,-12),(26,14),(-8,22),(-23,12)],col)
        poly([(-23,-14),(-8,-5),(26,-12),(12,-22)],light)
        poly([(-8,-5),(26,-12),(26,14),(-8,22)],shade)
