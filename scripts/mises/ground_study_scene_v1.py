"""Ground7-only source-quarter CUBIC recipe; original17 method stays exact."""
import struct
import numpy as np
from scripts.mises.taunt_scene_v1 import SourceScene,actions,assets,curves
from scripts.mises.ground_study_data_v1 import STUDY,need,TEMPLATE
from scripts.mises.cubic_interval import BITS,fit_rates,encode_interval
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose,serialize_tracks,_command
from scripts.godzilla.motion_samples import sample16

class GroundScene(SourceScene):
    def ground_packet(self,name):
        import figatree as FT
        spec=next(s for s in STUDY.values()if s['action']==name);duration=spec['duration'];loop=spec['loop']
        action=self.select(name);linear_bytes,report=export_action(self.profile,self.rig,action,loop=loop)
        linear=decode_tracks(linear_bytes,26);need(report['duration_ticks']==duration,'Actual own original declared ground duration')
        self.select(name);desired=np.array([self.sample(q/4,linear)[0]for q in range(duration*4+1)])
        fixed=np.array([[linear[j].sample(t)for j in range(26)]for t in range(duration+1)])
        if not loop:
            idle=decode_tracks((TEMPLATE/'animations/IDLE.bin').read_bytes(),26)
            idle_values=np.asarray([unpack_pose(idle[j].sample(0))for j in range(26)])
            hold=spec['move_end'];need(np.array_equal(fixed[hold:],np.repeat(fixed[-1:],duration-hold+1,axis=0)),
                'Finite original integer channels must actually hold before zero rates')
            need(np.array_equal(desired[hold*4:],np.repeat(desired[-1:],(duration-hold)*4+1,axis=0)),
                'Finite all26 actual source locals must already hold exactly; no moving pose flattened')
        scripts={}
        for j in range(26):
            parts=[]
            for t in range(duration):
                rates=fit_rates(desired[t*4:t*4+5,j],fixed[t:t+2,j])
                if not loop and t>=spec['move_end']:rates=np.zeros((2,9),int)
                interval=encode_interval(fixed[t:t+2,j],rates)
                if not parts:parts.append(interval[:20])
                parts.append(interval[20:80])
            payload=b''.join(parts)
            if loop:
                displacement=-(len(payload)+2);need(-32768<=displacement<0,'Actual typed16 loop displacement, no clock alteration')
                payload+=_command(13)+struct.pack('>h',displacement)
            else:payload+=_command(0)
            scripts[j]=payload+bytes(-len(payload)%4)
        binary=serialize_tracks(scripts,26);need(len(binary)<=262140,'Complete new source File cap unchanged')
        count=duration*8+1 if loop else duration*4+5;values=np.empty((count,26,9))
        for j in range(26):
            pointer=(int.from_bytes(binary[j*4:j*4+4],'big')&65535)*4;info={}
            rows,end=sample16(binary,pointer,count,info=info,step=.25);integer,integer_end=FT.simulate16(binary,pointer,duration+1)
            need((end,integer_end,bool(info.get('looped')))==(duration*4,duration,loop),'Independent END/LOOP and source60Hz clocks')
            values[:,j]=[[row[b]for b in BITS]for row in rows]
            need(np.array_equal(np.array([[row[b]for b in BITS]for row in integer]),np.array([unpack_pose(v[j])for v in fixed])),
                'Every original per-tick packed integer endpoint exact')
        if loop:
            need(np.array_equal(values[:duration*4+1],values[duration*4:]),'Exact full second-cycle scalar loop parity')
        else:
            need(np.array_equal(values[spec['move_end']*4:],np.repeat(idle_values[None,:,:],len(values)-spec['move_end']*4,axis=0)),
                'All source-held native finite/END quarters must actually equal own Idle0')
        return binary,dict(report,actual_bytes=len(binary),quarter_samples=duration*4+1,
            actual_loop_or_finite_hold_verified=True,existing_shared_original17_recipe_unchanged=True),values[:duration*4+1],linear
