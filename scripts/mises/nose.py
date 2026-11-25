"""Original short nose: sloped bridge and a finite, blunt tip in profile."""


def nose_geometry(head):
    hx,hy,hz=head
    # Width, front depth, height. The two front tip rows create a blunt end,
    # rather than converging the entire bridge onto one protruding vertex.
    rows=[(.012,-.099,.061),(.015,-.122,.016),(.018,-.139,-.005),
          (.018,-.138,-.023),(.023,-.102,-.035)]
    points=[]
    for width,depth,height in rows:
        points.extend(((hx-width,hy+depth,hz+height),(hx+width,hy+depth,hz+height)))
    points.extend(((hx-.012,hy-.088,hz-.01),(hx+.012,hy-.088,hz-.01)))
    triangles=[]
    for row in range(4):
        a,b=row*2,(row+1)*2
        triangles.extend(((a,b,b+1),(a,b+1,a+1),(10,b,a),(11,a+1,b+1)))
    triangles.extend(((0,1,11),(0,11,10),(8,10,11),(8,11,9)))
    center=tuple(sum(p[axis] for p in points)/len(points) for axis in range(3))
    outward=[]
    for face in triangles:
        a,b,c=[points[index] for index in face]
        u=tuple(b[i]-a[i] for i in range(3));v=tuple(c[i]-a[i] for i in range(3))
        normal=(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
        direction=tuple((a[i]+b[i]+c[i])/3-center[i] for i in range(3))
        if sum(normal[i]*direction[i] for i in range(3))<0:face=(face[2],face[1],face[0])
        outward.append(face)
    return points,outward
