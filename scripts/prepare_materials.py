"""Author initial Deadlock PBR materials using the exported persona textures."""
import json
import re
from PIL import Image
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
manifest=json.loads((ROOT/'staging/native_source_manifest.json').read_text())
outputs=[]
translations=[]
for name,images in manifest['materials'].items():
    if '.' in name:continue
    def find(fragment):
        return next((x['staged_texture'] for x in images if fragment in x['name'].lower() and '_orm_' not in x['name']),None)
    color=find('_color')
    normal=find('_normal')
    assert color,(name,'missing color')
    # Parameter names are taken from Rem's installed pbr.vfx material source.
    values={'shader':'pbr.vfx','F_USE_NPR_LIGHTING':'1','F_USE_STATUS_EFFECTS_PROXY':'1',
            'TextureColor1':color,'TextureRoughness1':'[0.75 0.75 0.75 0]',
            'TextureMetalness1':'[0 0 0 0]','TextureAmbientOcclusion1':'[1 1 1 0]',
            'g_vColorTint1':'[1 1 1 0]'}
    if normal:values['TextureNormal1']=normal
    dynamic={}
    reference=ROOT/'assets/invoker_persona/material_reference'/(name+'.vmat')
    if reference.exists():
        source=dict(re.findall(r'"([^"\n]+)"\s*"([^"\n]*)"',reference.read_text()))
        def image_for(key):
            value=source.get(key,'')
            path=reference.parent/Path(value).name
            return Image.open(path).convert('L') if value.endswith('.png') and path.exists() else None
        def stage(image,label):
            path=ROOT/'staging/content/materials/models/invoker_rem/textures'/(name+'_'+label+'.png')
            image.save(path)
            return path.relative_to(ROOT/'staging/content').as_posix()
        exponent=image_for('TextureSpecularExponent')
        if exponent:
            scalar=float(source.get('g_flSpecularExponent',32))
            # Approximate a Phong lobe with GGX perceptual roughness.
            rough=exponent.point([round(255*max(.35,min(.95,(2/(2+scalar*v/255))**.25))) for v in range(256)])
            values['TextureRoughness1']=stage(rough,'roughness')
        for source_key,target_key,label in [('TextureMetalnessMask','TextureMetalness1','metalness'),('TextureRimMask','TextureRimLightMask1','rim')]:
            image=image_for(source_key)
            if image:values[target_key]=stage(image,label)
        emission=image_for('TextureSelfIllumMask')
        if emission and emission.getextrema()[1]>0:
            values.update(F_SELF_ILLUM='1',TextureSelfIllumMask1=stage(emission,'selfillum'),g_flSelfIllumScale1='1.0',g_flSelfIllumAlbedoFactor1='1.0')
        if name=='invoker_trainer_dragon':
            detail=reference.parent/Path(source['TextureDetail']).name
            mask=image_for('TextureDetailMask')
            assert detail.exists() and mask is not None
            values.update(F_DETAIL='1',F_RENDER_BACKFACES='1',F_ALPHA_TEST='1',g_flAlphaTestReference='0.5',
                TextureDetail=stage(Image.open(detail).convert('RGB'),'fire_detail'),TextureDetailMask=stage(mask,'fire_detailmask'),
                g_nDetailBlendMode='1',g_flDetailBlendFactor1='0.35',g_vDetailColorTint1='[1 1 1 0]')
            dynamic['g_vDetailTexCoordOffset1']='return frac(float2(0,.2)*time());'
        translations.append({'material':name,'source_shader':source.get('shader'),
                             'target_shader':'pbr.vfx','roughness':'Phong exponent to GGX approximation' if exponent else 'provisional constant',
                             'mask_inputs':[k for k in values if k in ('TextureMetalness1','TextureRimLightMask1','TextureSelfIllumMask1')],
                             'unsupported':['Dota diffuse/fresnel warp ramps and character cubemap are not interchangeable with Deadlock NPR scene lighting.']})
    target=ROOT/'staging/content/models/invoker_rem'/(name+'.vmat')
    target.write_text('"Layer0"\n{\n'+''.join('\t'+json.dumps(k)+'\t'+json.dumps(v)+'\n' for k,v in values.items())+
        ('\t"DynamicParams"\n\t{\n'+''.join('\t\t'+json.dumps(k)+'\t'+json.dumps(v)+'\n' for k,v in dynamic.items())+'\t}\n' if dynamic else '')+'}\n')
    outputs.append(str(target.relative_to(ROOT/'staging/content')))
(ROOT/'staging/material_build.json').write_text(json.dumps({'materials':outputs,
    'status':'Dota-authored rim, metalness and emissive masks translated; roughness approximates source specular exponent. In-game lighting review required.',
    'translations':translations},indent=2))
print('AUTHORED',len(outputs),'PBR materials')
