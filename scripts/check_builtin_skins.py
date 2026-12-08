"""CI checks for bundled packs; visual/production acceptance remains separate."""
import argparse
import hashlib
from importlib.resources import files
import json
from pathlib import Path
import tempfile
import xml.etree.ElementTree as ET
from io import BytesIO
from PIL import Image,ImageChops,ImageDraw
from unchartable import load_skin_pack,render,ChartConfig,PillowChartConfig,Figure,NumericWidget,NumericValue,FontProvider,TextLayout
from unchartable.scene import Scene,Group
from unchartable.skin_widgets import symbol_items
from unchartable.skin_styles import resolve_skin_styles,contrast
from unchartable.skin_pack.distribution import export_skin_pack
from unchartable.skin_pack.catalogue import PROFILE

ROOT=Path(__file__).resolve().parents[1]
CONTROLS=('title_close','title_minimize','title_maximize','title_restore')
STATES=('normal','hover','pressed','focused','disabled','active','inactive')


def check_pack(root,expected_profile,output=None):
    """Return actionable failures and coverage, never silently skip a failed check."""
    result=dict(id=root.name,profile=expected_profile,checks=[],errors=[],renders=0)
    def check(name,fn):
        try:fn();result['checks'].append(name)
        except Exception as exc:result['errors'].append(dict(check=name,message=str(exc)))
    try:
        pack=load_skin_pack(root)
        if pack.manifest.id!=root.name or pack.manifest.profile!=expected_profile:raise ValueError('Pack identity/profile differs from locked inventory')
    except Exception as exc:
        result['errors'].append(dict(check='schema/profile',message=str(exc)));return result
    result['checks'].append('schema/profile')
    resources=['manifest.json',pack.manifest.defs_href,*[s['href'] for s in (pack.manifest.resources or {}).values()]]
    result['resource_sha256']={name:hashlib.sha256((pack.root/name).read_bytes()).hexdigest() for name in resources}
    def archive():
        with tempfile.TemporaryDirectory() as tmp:
            path=export_skin_pack(pack,Path(tmp)/'skin.zip');other=load_skin_pack(path)
            if any((pack.root/name).read_bytes()!=(other.root/name).read_bytes() for name in resources):raise ValueError('Directory/ZIP contents differ')
    # Resources are checked by both loaders; export identity includes their bytes.
    check('directory/ZIP',archive)
    styles=resolve_skin_styles(pack.manifest)
    def typography():
        layout=TextLayout(FontProvider())
        for role,spec in styles['typography'].items():
            layout.shape('Type -3.250',spec['size'],spec['family'],weight=spec['weight'],style=spec['style'])
        for family in ('sans-serif','monospace','serif'):layout.shape('⌄▸✓⌘⇧⌃→−',16,family)
        for key,bg in (('roles','background'),('emphasis_roles','emphasis_background')):
            for colour in styles['syntax'][key].values():
                if contrast(colour,styles['syntax'][bg])<4.5:raise ValueError('Syntax contrast below 4.5:1')
    check('portable typography/contrast',typography)
    def raster(family,name,w,h,state='normal'):
        nodes=symbol_items(pack,family,name,w,h,state)
        scene=Scene(max(64,w),max(64,h),(Group(nodes),))
        for config in (ChartConfig,PillowChartConfig):
            data=render(scene,config=config).data;result['renders']+=1
            if not data:raise ValueError('Empty render')
        image=Image.open(BytesIO(data)).convert('RGBA').crop((0,0,w,h))
        if image.getchannel('A').getbbox() is None:raise ValueError('Invisible artwork')
        return image
    for family,entries in pack.manifest.families.items():
        for name,entry in entries.items():
            w=max(320,entry.min_width or 1);h=max(220,entry.min_height or 1)
            check(f'artwork/{family}/{name}',lambda f=family,n=name,w=w,h=h:raster(f,n,w,h))
    if expected_profile==PROFILE:
        index={e.get('id'):e for e in ET.fromstring((pack.root/pack.manifest.defs_href).read_text(encoding='utf-8')).iter() if e.tag.endswith('symbol')}
        sheet=Image.new('RGB',(len(CONTROLS)*100,len(STATES)*60),styles['palette']['canvas']);draw=ImageDraw.Draw(sheet)
        for col,name in enumerate(CONTROLS):
            entry=pack.manifest.families['chrome'][name]
            def geometry(entry=entry):
                for identifier in {entry.symbol,*(entry.state_symbols or {}).values()}:
                    box=list(map(float,index[identifier].get('viewBox','').split()))
                    if len(box)!=4 or box[2]<=0 or box[3]<=0 or abs(box[2]/box[3]-1)>.001:raise ValueError(f'{identifier}: square title-control coordinate system required at 20×20')
                if entry.intrinsic_width!=entry.intrinsic_height:raise ValueError('Title-control intrinsic dimensions must be square')
            check(f'control geometry/{name}',geometry)
            for row,state in enumerate(STATES):
                def control(name=name,state=state,col=col,row=row):
                    image=raster('chrome',name,20,20,state)
                    if image.getchannel('A').getbbox() is None:raise ValueError('Invisible control')
                    background=Image.new('RGBA',image.size,styles['palette']['canvas']);background.alpha_composite(image)
                    visible=sum(contrast('#%02x%02x%02x'%pixel[:3],styles['palette']['canvas'])>=3 for pixel in background.getdata())
                    if visible<4:raise ValueError('Control lacks visible contrast against its resolved canvas')
                    sheet.paste(image,(col*100+4,row*60+4),image)
                    draw.text((col*100+4,row*60+28),name.removeprefix('title_'),fill=styles['palette']['text'])
                    draw.text((col*100+4,row*60+42),state,fill=styles['palette']['text'])
                check(f'control/{name}/{state}',control)
        if output:sheet.save(output/(root.name+'-controls.png'))
        def missing_indicator():
            class Config(PillowChartConfig):
                def get_skin_pack(self):return pack
            images=[]
            for value in (None,0):
                widget=NumericWidget('signal',NumericValue(value,0,1),'indicator',show_text=False)
                images.append(Image.open(BytesIO(render(Figure(widget,64,64,padding=16),config=Config).data)).convert('RGB'))
            if ImageChops.difference(*images).getbbox() is None:raise ValueError('Unavailable indicator is indistinguishable from zero')
        check('missing indicator differs from zero',missing_indicator)
    else:result['not_applicable']=['desktop/instrument controls (limited declared profile)']
    return result


def validate(root,inventory,output):
    output.mkdir(parents=True,exist_ok=True)
    report=dict(schema='unchartable-skin-compliance/v1',scope='automated built-in profile compliance',errors=[],skins=[],manual_acceptance='pending: production scenes and human visual review are not certified by this validator')
    try:
        catalog=json.loads((root/'skins.json').read_text(encoding='utf-8'))
        entries=catalog['skins']
        if catalog.get('schema')!='svg-skin-catalog/v1' or not isinstance(entries,list) or any(not isinstance(e,dict) or not isinstance(e.get('id'),str) for e in entries):raise ValueError('Invalid skin catalogue schema/entries')
    except (OSError,ValueError,TypeError,KeyError) as exc:
        report['errors'].append('Catalogue: '+str(exc));entries=[]
    if any(profile!='desktop-instruments-v1' for profile in inventory.values()):report['errors'].append('Release inventory requires full desktop-instruments-v1 coverage for every bundled skin')
    ids=[e['id'] for e in entries]
    actual={p.parent.name for p in root.glob('*/manifest.json')}
    if len(set(ids))!=len(ids) or set(ids)!=set(inventory) or actual!=set(inventory):report['errors'].append('Catalogue, directories and locked inventory must contain identical unique IDs')
    for entry in entries:
        if entry['id'] not in inventory:continue
        if entry.get('profile')!=inventory[entry['id']] or entry.get('href')!=entry['id']+'/':report['errors'].append('Catalogue identity/profile mismatch: '+entry['id'])
    for name,profile in inventory.items():report['skins'].append(check_pack(root/name,profile,output))
    report['not_certified']=['Exhaustive style-field consumption across every renderer and consumer scene','Production browser screenshots and human visual acceptance (CON-14)']
    report['passed']=not report['errors'] and all(not s['errors'] for s in report['skins'])
    (output/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=Path(str(files('unchartable').joinpath('data/skins'))))
    parser.add_argument('--output',type=Path,default=ROOT/'build/skin-compliance')
    args=parser.parse_args()
    inventory=json.loads((ROOT/'tests/fixtures/builtin-skin-profiles.json').read_text(encoding='utf-8'))
    report=validate(args.root,inventory,args.output)
    for error in report['errors']:print('FAIL catalogue: '+error)
    for skin in report['skins']:
        print(('FAIL' if skin['errors'] else 'PASS')+' '+skin['id']+' ('+skin['profile']+')')
        for error in skin['errors']:print('  '+error['check']+': '+error['message'])
    print('Report: '+str(args.output/'report.json'))
    raise SystemExit(0 if report['passed'] else 1)

if __name__=='__main__':main()
