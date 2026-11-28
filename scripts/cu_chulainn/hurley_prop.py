"""One explicitly original bronze hurley; no acquired actor/prop replacement."""
import struct,hashlib
from mathutils import Vector
from scripts.cu_chulainn.geometry import Geometry
from scripts.cu_chulainn.hurley_data import HURLEY_MESH,HURLEY_LENGTH_M
from scripts.cu_chulainn.native_props import mesh_data,relocate
from scripts.blitz_humanoid.profile import chain,target
from scripts.blitz_humanoid.model import command
def create(rig,idle_hand):
    import bpy
    if HURLEY_MESH in bpy.data.objects:raise ValueError('Never replace an existing source mesh')
    G=Geometry();owner='hand.R';grip=idle_hand.translation+Vector((0,-.018,0));G.limb(owner,grip+Vector((0,0,-.10)),grip+Vector((0,0,.66)),.012,.014,0,sides=6);G.limb(owner,grip+Vector((0,0,-.105)),grip+Vector((0,0,.12)),.017,.017,1,sides=6)
    # A flat, curved closed toe. Its source faces are kept explicitly separate
    # from shaft/grip for later physical sweet-spot/reflector fitting.
    outline=[(-.025,.60),(.015,.58),(.09,.625),(.16,.70),(.17,.775),(.12,.845),(.035,.85),(-.035,.78)];points=[grip+Vector((x,y,z))for y in(-.010,.010)for x,z in outline];n=len(outline);faces=[]
    for i in range(1,n-1):faces.extend(((0,i+1,i),(n,n+i,n+i+1)))
    for i in range(n):j=(i+1)%n;faces.extend(((i,j,n+j),(i,n+j,n+i)))
    start=len(G.faces);G.add(owner,points,faces,0);head_faces=list(range(start,len(G.faces)));deform=idle_hand@rig.data.bones[owner].matrix_local.inverted();inverse=deform.inverted();scaled=[]
    for v in G.vertices:
        p=Vector(v);p.z=grip.z+(p.z-grip.z)*HURLEY_LENGTH_M/.955;scaled.append(tuple(inverse@p))
    G.vertices=scaled;obj=G.save(HURLEY_MESH,rig,[bpy.data.materials['Bronze'],bpy.data.materials['Leather']],'Original bronze-hurley interpretation for the supplied ranked weapon concept; no game-rip/historical reconstruction claim');obj.hide_render=True;obj['cu_native_prop']='hurley';obj['owner_joint']='hand.R';obj['cu_hurley_head_faces']=head_faces;obj['original_design']='Closed bronze curved toe, shaft and leather grip; original Smash prop';return obj,dict(mesh=HURLEY_MESH,owner=owner,triangles=len(G.faces),head_faces=head_faces,total_length_m=HURLEY_LENGTH_M,grip_authoring_at_Idle=list(grip),actual_source_materials=[m.name for m in obj.data.materials],original_authored=True)
def append_native(profile,base_model,triangles,old_empty_display):
    data=bytearray(base_model);first=profile['donor']['character']['table_head'];fields=chain(data,first);pointers={p:target(data,p)for p in fields};old=dict(pointers);external=profile['donor']['character']['resource_head'];ext={p:target(data,p)for p in chain(data,external)};report=mesh_data(data,pointers,triangles);data.extend(bytes((-len(data))%8));hand=len(data)
    for display in(old_empty_display,report['display']):pointers[len(data)+4]=display;data.extend(command(0xDE000000,0))
    data.extend(command(0xDF000000));relocate(data,pointers,first)
    if len(data)>=0x3FFFC or any(target(data,p)!=v for p,v in old.items())or {p:target(data,p)for p in chain(data,external)}!=ext:raise ValueError('New original prop exceeds actual resource budget or changes old pointer destinations/dependencies')
    masked_old=bytearray(base_model);masked_new=bytearray(data[:len(base_model)])
    for p in old:masked_old[p:p+4]=masked_new[p:p+4]=bytes(4)
    if masked_old!=masked_new or chain(data,first)[:len(fields)]!=fields:raise ValueError('All old model bytes outside exact internal chain words/order must remain RAW exact')
    return bytes(data),dict(**report,hand_hurley_display=hand,reuses_actual_old_hand_empty_display=old_empty_display,old_internal_pointer_destinations_exact=True,old_external_dependency_graph_exact=True,all_old_nonpointer_bytes_exact=True,original_model_bytes=len(base_model),bytes=len(data),appended_bytes=len(data)-len(base_model),sha256=hashlib.sha256(data).hexdigest())
