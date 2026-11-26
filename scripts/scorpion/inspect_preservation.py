"""Read-only exact material-field diagnosis across original and saved study."""
import argparse
import json
from pathlib import Path
import sys
import bpy

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.scorpion.source_contract import PACKAGE,sha,scene_fingerprint


def materials():
    out={}
    for material in bpy.data.materials:
        nodes=[];links=[]
        if material.node_tree:
            for node in material.node_tree.nodes:
                inputs=[]
                for socket in node.inputs:
                    value=getattr(socket,'default_value',None)
                    if hasattr(value,'__iter__') and not isinstance(value,str):value=tuple(value)
                    inputs.append((socket.name,str(value)))
                nodes.append(dict(name=node.name,type=node.type,inputs=inputs))
            links=[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in material.node_tree.links]
        out[material.name]=dict(use_nodes=material.use_nodes,diffuse_color=list(material.diffuse_color),nodes=nodes,links=links)
    return out


def main():
    p=argparse.ArgumentParser();p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);folder=a.output_dir.resolve()
    report=json.loads((folder/'authoring.json').read_text());source=PACKAGE/'scorpion.blend';candidate=Path(report['candidate']);hashes=[sha(p) for p in (source,candidate)]
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);old=materials();first=scene_fingerprint()
    bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False);new=materials();second=scene_fingerprint()
    differences={n:dict(old=v,new=new.get(n)) for n,v in old.items() if new.get(n)!=v}
    result=dict(old_materials=list(old),new_materials_only=sorted(set(new)-set(old)),material_differences=differences,
        original_fingerprints=first,candidate_fingerprints=second,sources_unchanged=hashes==[sha(p) for p in (source,candidate)])
    (folder/'material-diagnostic.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(differing_old_materials=list(differences),added_materials=result['new_materials_only'],sources_unchanged=result['sources_unchanged'])))


if __name__=='__main__':main()
