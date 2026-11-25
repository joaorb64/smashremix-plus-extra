"""Small original rigid-geometry primitives for the owned Irish-warrior scene."""
import math
import bpy
from mathutils import Vector


class Geometry:
    def __init__(self):
        self.vertices=[];self.faces=[];self.owners=[];self.material_ids=[]

    def add(self,owner,points,triangles,material):
        start=len(self.vertices)
        self.vertices.extend(tuple(p) for p in points)
        self.owners.extend([owner]*len(points))
        self.faces.extend(tuple(start+i for i in face) for face in triangles)
        self.material_ids.extend([material]*len(triangles))

    def box(self,owner,center,radii,material):
        center=Vector(center)
        points=[center+Vector((x*radii[0],y*radii[1],z*radii[2]))
                for x,y,z in ((-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),
                              (-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1))]
        self.add(owner,points,((0,2,1),(0,3,2),(4,5,6),(4,6,7),
            (0,1,5),(0,5,4),(1,2,6),(1,6,5),(2,3,7),(2,7,6),(3,0,4),(3,4,7)),material)

    def ellipsoid(self,owner,center,radii,material,sides=8,rings=4):
        points,rows,triangles=[],[],[]
        for r in range(rings+1):
            phi=-math.pi/2+math.pi*r/rings;row=[]
            for n in range(1 if r in (0,rings) else sides):
                theta=2*math.pi*n/sides;row.append(len(points))
                points.append(Vector(center)+Vector((radii[0]*math.cos(phi)*math.cos(theta),
                    radii[1]*math.cos(phi)*math.sin(theta),radii[2]*math.sin(phi))))
            rows.append(row)
        for low,high in zip(rows,rows[1:]):
            for n in range(sides):
                nxt=(n+1)%sides
                if len(low)==1:triangles.append((low[0],high[nxt],high[n]))
                elif len(high)==1:triangles.append((low[n],low[nxt],high[0]))
                else:triangles.extend(((low[n],low[nxt],high[nxt]),(low[n],high[nxt],high[n])))
        self.add(owner,points,triangles,material)

    def limb(self,owner,a,b,ra,rb,material,sides=8):
        a,b=Vector(a),Vector(b);rotation=(b-a).to_track_quat('Z','Y');points=[]
        for origin,radius in ((a,ra),(b,rb)):
            points.extend(origin+rotation@Vector((radius*math.cos(2*math.pi*n/sides),
                radius*math.sin(2*math.pi*n/sides),0)) for n in range(sides))
        points.extend((a,b));triangles=[]
        for n in range(sides):
            nxt=(n+1)%sides
            triangles.extend(((n,nxt,nxt+sides),(n,nxt+sides,n+sides),
                              (2*sides,nxt,n),(2*sides+1,n+sides,nxt+sides)))
        self.add(owner,points,triangles,material)

    def disc(self,owner,center,radius,depth,material,sides=12):
        """Closed, slightly dished shield lying in the X/Z plane, front -Y."""
        center=Vector(center);points=[]
        for y in (-depth/2,depth/2):
            points.extend(center+Vector((radius*math.cos(2*math.pi*n/sides),y,
                        radius*math.sin(2*math.pi*n/sides))) for n in range(sides))
        points.extend((center+Vector((0,-depth,0)),center+Vector((0,depth/2,0))))
        triangles=[]
        for n in range(sides):
            nxt=(n+1)%sides
            triangles.extend(((2*sides,n,nxt),(2*sides+1,nxt+sides,n+sides),
                              (n,n+sides,nxt+sides),(n,nxt+sides,nxt)))
        self.add(owner,points,triangles,material)

    def save(self,name,rig,materials,source_kind):
        mesh=bpy.data.meshes.new(name+'Geometry');mesh.from_pydata(self.vertices,[],self.faces);mesh.update()
        obj=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(obj)
        for material in materials:mesh.materials.append(material)
        for polygon,material in zip(mesh.polygons,self.material_ids):polygon.material_index=material
        for name in sorted(set(self.owners)):
            group=obj.vertex_groups.new(name=name)
            group.add([i for i,owner in enumerate(self.owners) if owner==name],1,'REPLACE')
        modifier=obj.modifiers.new('Native rigid skeleton','ARMATURE');modifier.object=rig
        obj['source_kind']=source_kind
        return obj
