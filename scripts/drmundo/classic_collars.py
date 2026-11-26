"""Verified source-contour closures for an ignored calibrated Mundo candidate.

The original textured surface stays intact. Each added strip/cap derives from
one actual closed source ring; unrelated or branched components are never joined.
"""
from collections import Counter,defaultdict
import numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon


def triangulate(points):
    result=[]
    for triangle in tessellate_polygon([points]):
        if all(isinstance(v,int) for v in triangle):
            if any(v<0 or v>=len(points) for v in triangle):raise ValueError('Source cap tessellation index outside ring')
            result.append([points[v] for v in triangle])
        else:result.append([Vector(v) for v in triangle])
    if any(min((p-q).length_squared for q in points)>1e-10 for triangle in result for p in triangle):
        raise ValueError('Source cap tessellation invented a contour vertex')
    return result


def close_source_rings(records,rig,compact=False):
    key=lambda point:tuple(round(float(v),6) for v in point)
    counts=defaultdict(Counter);info={};points={}
    for owner,triangle,uvs,material in records:
        corners=[key(p) for p in triangle]
        for p in corners:points[p]=p
        for i,(a,b) in enumerate(zip(corners,corners[1:]+corners[:1])):
            if a==b:continue
            edge=tuple(sorted((a,b)));counts[owner][edge]+=1
            info[owner,edge]=(a,b,uvs[i],uvs[(i+1)%3],material)
    # Split T junctions introduced by different UV-tile divisions. This changes
    # only the boundary graph; every original source triangle remains untouched.
    candidates=np.asarray(list(points),dtype=float);split_counts=defaultdict(Counter);split_info={};split_number=0
    for owner,edges in counts.items():
        for edge,count in edges.items():
            if count!=1:continue
            a,b,ua,ub,material=info[owner,edge];start=np.asarray(a);delta=np.asarray(b)-start;length=float(delta@delta)
            if length<1e-16:continue
            t=((candidates-start)@delta)/length;distance=np.sum((candidates-start-t[:,None]*delta)**2,axis=1)
            positions=[(0,a),(1,b)]
            for index in np.nonzero((t>1e-7)&(t<1-1e-7)&(distance<4e-12))[0]:positions.append((float(t[index]),tuple(candidates[index])))
            positions=sorted(set(positions));split_number+=max(0,len(positions)-2)
            for (ta,pa),(tb,pb) in zip(positions,positions[1:]):
                segment=tuple(sorted((pa,pb)));split_counts[owner][segment]+=1
                uva=tuple(x+(y-x)*ta for x,y in zip(ua,ub));uvb=tuple(x+(y-x)*tb for x,y in zip(ua,ub))
                split_info[owner,segment]=(pa,pb,uva,uvb,material)
    owners_by_edge=defaultdict(set)
    for owner,edges in split_counts.items():
        for edge,count in edges.items():
            if count==1:owners_by_edge[edge].add(owner)
    pairs=defaultdict(list)
    for edge,owners in owners_by_edge.items():
        if len(owners)==2:pairs[tuple(sorted(owners))].append(edge)
    def ancestor(a,b):
        parent=rig.data.bones[b].parent
        while parent:
            if parent.name==a:return True
            parent=parent.parent
        return False
    additions=[];rings=[];skipped=[];strip_count=cap_count=0
    for pair,edges in pairs.items():
        adjacency=defaultdict(set)
        for a,b in edges:adjacency[a].add(b);adjacency[b].add(a)
        remaining=set(adjacency)
        while remaining:
            todo=[remaining.pop()];component=set(todo)
            while todo:
                for other in adjacency[todo.pop()]&remaining:remaining.remove(other);component.add(other);todo.append(other)
            if not all(len(adjacency[p])==2 for p in component):
                skipped.append(dict(owners=pair,reason='not_closed_degree2_source_ring',vertices=len(component)));continue
            ordered=[min(component)];previous=None;current=ordered[0]
            while True:
                following=next(p for p in sorted(adjacency[current]) if p!=previous)
                if following==ordered[0]:break
                if following in ordered:raise ValueError('Source contour traversal crossed itself')
                ordered.append(following);previous,current=current,following
            if len(ordered)!=len(component):raise ValueError('Source ring does not cover its component')
            parent,child=pair if ancestor(pair[0],pair[1]) else pair[::-1]
            if not ancestor(parent,child):
                skipped.append(dict(owners=pair,reason='owners_are_not_ancestor_and_child'));continue
            pivot=rig.data.bones[child].head_local.copy();rim=[Vector(p) for p in ordered]
            center=sum(rim,Vector())/len(rim);radius=max((p-center).length for p in rim);extent=(pivot-center).length
            if radius>.50 or extent>max(.40,2*radius):
                skipped.append(dict(owners=pair,reason='source_contour_too_far_from_native_pivot',radius_m=radius,pivot_distance_m=extent));continue
            cap=triangulate(rim)
            if len(cap)!=len(rim)-2:
                skipped.append(dict(owners=pair,reason='source_contour_not_simple_triangulatable'));continue
            normal=sum((a.cross(b) for a,b in zip(rim,rim[1:]+rim[:1])),Vector())
            if normal.length<1e-8:
                skipped.append(dict(owners=pair,reason='zero_projected_source_contour_area'));continue
            normal.normalize()
            contour_area=abs(sum(normal.dot(a.cross(b)) for a,b in zip(rim,rim[1:]+rim[:1])))/2
            cap_area=sum(abs(normal.dot((b-a).cross(c-a)))/2 for a,b,c in cap)
            if abs(contour_area-cap_area)>max(1e-7,contour_area*1e-5):
                skipped.append(dict(owners=pair,reason='source_contour_cap_area_or_winding_mismatch'));continue
            # Source ring shape is retained and inset. Its internal cross-section
            # meets at the real joint while original silhouette/UVs stay intact.
            needs_overlap=not compact or set(pair) in (
                {'spine','upper_arm.L'},{'spine','upper_arm.R'},
                {'upper_arm.L','forearm.L'},{'upper_arm.R','forearm.R'},
                {'pelvis','thigh.L'},{'pelvis','thigh.R'},{'pelvis','spine'})
            inset=.60 if compact else .72
            inner=[pivot+(point-center)*inset for point in rim] if needs_overlap else rim
            triangles=triangulate(inner)
            if len(triangles)!=len(inner)-2:raise ValueError('Inset source contour lost topology')
            index_lookup={p:i for i,p in enumerate(ordered)}
            for owner in pair:
                first_edge=tuple(sorted((ordered[0],ordered[1])));first_a,first_b,*_=split_info[owner,first_edge]
                reverse=first_a==ordered[0] and first_b==ordered[1]
                for i,(a,b) in enumerate(zip(ordered,ordered[1:]+ordered[:1])):
                    edge=tuple(sorted((a,b)));pa,pb,ua,ub,material=split_info[owner,edge]
                    ia=index_lookup[pa];ib=index_lookup[pb];ap=Vector(pa);bp=Vector(pb)
                    if needs_overlap:
                        additions.extend(((owner,[bp,ap,inner[ia]],[ub,ua,ua],material),
                                          (owner,[bp,inner[ia],inner[ib]],[ub,ua,ub],material)))
                        strip_count+=2
                for triangle in triangles:
                    if reverse:triangle=triangle[::-1]
                    indices=[min(range(len(inner)),key=lambda i:(inner[i]-p).length_squared) for p in triangle]
                    # Sample existing neighboring source tile/UV; no new pixels.
                    edge=tuple(sorted((ordered[indices[0]],ordered[(indices[0]+1)%len(ordered)])))
                    pa,pb,ua,ub,material=split_info[owner,edge];uv=tuple((x+y)/2 for x,y in zip(ua,ub))
                    additions.append((owner,list(triangle),[uv,uv,uv],material));cap_count+=1
            rings.append(dict(owners=pair,parent=parent,child=child,source_vertices=len(rim),closed_simple_ring=True,
                source_radius_m=radius,source_center_to_pivot_m=extent,inset_scale=inset if needs_overlap else 1,native_pivot=list(pivot),
                mode='bounded_source_overlap' if needs_overlap else 'ear_clipped_original_source_contour',
                source_contour_points=[list(p) for p in rim],cap_triangles_per_owner=len(triangles),components_joined=False))
            rings[-1].update(source_projected_area_m2=contour_area,triangulated_projected_area_m2=cap_area)
    report=dict(source_graph_t_junction_splits=split_number,source_closed_rings=rings,skipped_components=skipped,
        collar_triangles=strip_count,cap_triangles=cap_count,original_source_triangles=len(records),
        added_triangles=len(additions),original_source_surface_unchanged=True,
        material_mode='existing source edge tiles and UV samples; original diffuse unchanged')
    return records+additions,report
