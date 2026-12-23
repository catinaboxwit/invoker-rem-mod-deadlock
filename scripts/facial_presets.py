"""Named expression library and authored event envelopes in controller space."""
from facial_data import controls_at,flex_weights


def smooth(a,b,x):
    x=max(0,min(1,(x-a)/(b-a)))
    return x*x*(3-2*x)


def blend(a,b,w):
    return {n:a[n]+(b[n]-a[n])*w for n in a}


class PersonaFaces:
    def __init__(self,morph,scenes):
        self.morph,self.scenes=morph,scenes
        self.base=controls_at(morph,scenes,'idle',0)
        self.sources={n:controls_at(morph,scenes,n,1,self.base) for n in scenes}
        self.presets={'Idle_Smile':dict(self.base),'Idle_Curious':dict(self.base),
            'Ranged_Focus':blend(self.base,self.sources['cast'],.65),
            'Cast_Focus':dict(self.sources['cast']),'Cast_Release':dict(self.sources['ability']),
            'Damage_Wince':blend(self.base,self.sources['failure'],.8),
            'Damage_Heavy':dict(self.sources['failure']),'Smirk':dict(self.sources['kill']),
            'Victory':dict(self.sources['win']),'Blink':dict(self.base)}
        self.presets['Idle_Curious'].update(innerBrowRaiser=.28,browLowerer=.36,outerBrowRaiser=.15)
        self.presets['Ranged_Focus'].update(squint=.2)
        self.presets['Cast_Release'].update(jawOpen=.10,neutral_closed=.65)
        self.presets['Damage_Wince'].update(eyeClosedAndLidRaiser=.10,squint=.48,jawClencher=.3,noseWrinkler=.48,
            lipCornerPuller_L=.32,lipCornerDepressorAndSharpLipPuller=.36)
        self.presets['Damage_Heavy'].update(eyeClosedAndLidRaiser=.06,jawOpen=.3,neutral_closed=.25,noseWrinkler=.6,
            lipCornerPuller_L=.05,lipCornerDepressorAndSharpLipPuller=.05,lowerLipDepressorAndChinRaiser=.3)
        self.presets['Blink'].update(eyeClosedAndLidRaiser=0)
        self.presets['Idle_Smile'].update(jawOpen=0,neutral_closed=1)

    def idle(self,time):
        pose=controls_at(self.morph,self.scenes,'idle',time%11.6)
        pose.update(jawOpen=0,neutral_closed=1,upperLipsTowardAndPart=.5,lowerLipsTowardAndPart=.5)
        return pose

    def event(self,kind,time,phase):
        base=self.idle(time)
        if kind=='ranged':
            amount=smooth(0,.22,phase)*(1-smooth(.65,1,phase))
            return blend(base,self.presets['Ranged_Focus'],amount)
        if kind=='cast':
            amount=smooth(0,.15,phase)*(1-smooth(.75,1,phase))
            release=smooth(.35,.60,phase)*(1-smooth(.70,.90,phase))
            target=blend(self.presets['Cast_Focus'],self.presets['Cast_Release'],release)
            return blend(base,target,amount)
        if kind in ('damage','damage_heavy'):
            amount=smooth(0,.07,phase)*(1-smooth(.22,1,phase))
            return blend(base,self.presets['Damage_Heavy' if kind=='damage_heavy' else 'Damage_Wince'],amount)
        if kind=='move':
            target=dict(base)
            target['squint']=max(target['squint'],.10)
            return target
        return base

    def catalog(self):
        return {'source_scenes':{n:{'controllers':p,'morph_weights':flex_weights(self.morph,p)} for n,p in self.sources.items()},
                'presets':{n:{'controllers':p,'morph_weights':flex_weights(self.morph,p)} for n,p in self.presets.items()},
                'default':'Idle_Smile', 'source_curve_interpolation':'Bounded smoothstep approximation of ease-in/ease-out VCD curves.'}
