"""Own33 local return basis in original source-bone units, unchanged2e-5.

Original source43 guard remains separate. Raw global native FK roundtrip is
diagnostic; rotation is dimensionless and translation is never compared to a
source-space threshold while still expressed in model-native units.
"""
import numpy as np
from scripts.trex.native33_selected import JA


class SourceReturnObserver:
    def __init__(self,rows,conversion,source_rig_world,source_rest):
        bind=np.asarray([r['bind_world_native']for r in rows]);inverse=np.linalg.inv(conversion)
        self.transforms=[];self.rest_inverse=[]
        for row in rows:
            i,parent=row['index'],row['parent']
            source_bind=np.asarray(source_rig_world)@np.asarray(source_rest[row['source_role']])
            h=np.linalg.inv(source_bind)@inverse@bind[i]
            self.transforms.append((h,np.linalg.inv(h)))
            local=bind[i]if parent is None else np.linalg.inv(bind[parent])@bind[i]
            self.rest_inverse.append(np.linalg.inv(local))

    def bases(self,values):
        result=[]
        for i,(value,(h,hi))in enumerate(zip(values,self.transforms)):
            local=np.asarray(JA.matrix(dict(zip(JA.EDITABLE,map(float,np.asarray(value,np.float32))))),np.float32).astype(float)
            result.append(h@self.rest_inverse[i]@local@hi)
        return np.asarray(result)

    def compare(self,first,returned):
        delta=np.abs(self.bases(returned)-self.bases(first))
        return dict(translation_source_units=float(delta[:,:3,3].max()),
            rotation_scale_dimensionless=float(delta[:,:3,:3].max()))
