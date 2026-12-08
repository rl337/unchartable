"""Reproduce bundled appearance resources without importing downstream code.

OS colours/geometry are transcribed from NeoStudio's simulator_config at
 e4d5f509927771b6d888a3ac008a70efa1d272dc. Application skins remain separate
from the desktop; commands, text, timelines and layout remain host data.
Socials palettes preserve the six-colour native palette definitions.
"""
from pathlib import Path
import json
import xml.etree.ElementTree as ET
from unchartable import SkinPackConfig, bake_desktop_skin_pack, validate_skin_pack
from unchartable.widget_skin import NAMED_PALETTES
from unchartable.skin_pack.bubble_trouble import bake_bubble_trouble
from unchartable.skin_pack.studio_bake import bake_studio_skin

ROOT=Path(__file__).resolve().parents[1]/'src/unchartable/data/skins'
# id: surface, ink, accent, border, title, desktop, menu, dock, corner
OS_SKINS={
 'neostudio-macos':('#252830','#d4d4d4','#007acc','#393d47','#2d2d30','#536277','#f1f2f4','#d9e0e4',12),
 'neostudio-linux':('#111417','#d9dee3','#c7f0bd','#68717a','#303840','#263238','#161b20','#303840',10),
 'neostudio-vscode':('#1e1e1e','#c9cbd0','#007acc','#555b66','#2d2d30','#151a22','#252a34','#252a34',0),
 'neostudio-lm-studio':('#1d1f24','#c9cbd0','#715bc8','#555b66','#302940','#24203a','#302940','#302940',18),
}


def write_pack(name, config, *, palette=None, os_style=None):
    dest=ROOT/name
    bake_desktop_skin_pack(config,dest)
    manifest=json.loads((dest/'manifest.json').read_text())
    if palette:manifest['palette']=palette
    styles=json.loads((ROOT/'styles.json').read_text())
    if name in styles:manifest['styles']=styles[name]
    if os_style:
        tree=ET.parse(dest/'skin-defs.svg');symbols={n.get('id'):n for n in tree.getroot().iter() if n.tag.endswith('symbol')}
        for part,colour in (('desktop',os_style[5]),('menu_bar',os_style[6]),('taskbar',os_style[6]),('dock',os_style[7])):
            symbol=symbols['chrome-'+part]
            for child in list(symbol):symbol.remove(child)
            ET.SubElement(symbol,'{http://www.w3.org/2000/svg}rect',dict(x='0',y='0',width='120',height='32',fill=colour,rx='2' if part=='dock' else '0'))
        # Recreate the supplied pointer outline; its motion/hotspot stays in the host.
        pointer=symbols['chrome-pointer'];pointer.set('viewBox','0 0 24 24')
        for child in list(pointer):pointer.remove(child)
        ET.SubElement(pointer,'{http://www.w3.org/2000/svg}path',{'d':'M2 1 L2 21 L7.5 15.5 L11.5 23 L14.5 21.5 L10.5 14 L18 14 Z','fill':'#ffffff','stroke':'#111111' if name=='neostudio-linux' else '#111318','stroke-width':'1.5','vector-effect':'non-scaling-stroke'})
        ns='{http://www.w3.org/2000/svg}'
        defs=next(n for n in tree.getroot().iter() if n.tag.endswith('defs'))
        chrome=manifest['families']['chrome']
        manifest.setdefault('styles',{}).setdefault('window',{}).update(
            title_background=os_style[4],active_title_background=os_style[4],
            title_height=config.title_height,margin=(config.title_height-20)/2)
        # Authored fills must survive global chrome state paints.
        manifest['states']['window_controls']={state:{'stroke':config.edge_idle} for state in manifest['states']['chrome']}
        title=ET.SubElement(defs,ns+'symbol',{'id':'chrome-title_bar','viewBox':'0 0 120 32'})
        ET.SubElement(title,ns+'rect',dict(x='0',y='0',width='120',height='32',fill=os_style[4]))
        chrome['title_bar']={'symbol':'chrome-title_bar','fit':'stretch','intrinsic':{'width':120,'height':32},'state_group':'window_controls'}
        if name!='neostudio-linux':
            glyphs={'title_close':'M12 12 L20 20 M20 12 L12 20','title_minimize':'M11 16 L21 16','title_maximize':'M12 12 H20 V20 H12 Z','title_restore':'M14 11 H21 V18 H18 M11 14 H18 V21 H11 Z'}
            for part,color in (('title_close','#ff5f57'),('title_minimize','#febc2e'),('title_maximize','#28c840'),('title_restore','#28c840')):
                entry=chrome[part];entry['state_group']='window_controls';entry['state_symbols']={}
                for state in ('normal',*manifest['states']['chrome']):
                    sid='chrome-'+part+('' if state=='normal' else '-'+state)
                    if state=='normal':
                        symbol=symbols[sid]
                        for child in list(symbol):symbol.remove(child)
                    else:symbol=ET.SubElement(defs,ns+'symbol',{'id':sid,'viewBox':'0 0 32 32'})
                    muted=state in ('inactive','disabled','unavailable')
                    ET.SubElement(symbol,ns+'circle',{'cx':'16','cy':'16','r':'11','fill':'#a5a5a5' if muted else color})
                    if state!='normal' or part=='title_restore':
                        # Filled paths avoid state stroke repainting the identifying glyph.
                        ET.SubElement(symbol,ns+'path',{'d':glyphs[part],'fill':'none','stroke':config.edge_idle,'stroke-width':'2'})
                    entry['state_symbols'][state]=sid
        ET.register_namespace('','http://www.w3.org/2000/svg');tree.write(dest/'skin-defs.svg',encoding='unicode')
    (dest/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    if name in ('neostudio-vscode','neostudio-lm-studio'):decorate_identity(dest,name)
    validate_skin_pack(dest)


def upgrade_basic(destination):
    """Extend legacy artwork with the complete vocabulary without changing its geometry.

    Existing window slices, button and optional flowchart symbols remain authoritative.
    Running this again is deterministic, including on an already upgraded pack.
    """
    dest=Path(destination)
    original=json.loads((dest/'manifest.json').read_text())
    old_tree=ET.parse(dest/'skin-defs.svg')
    def retained(symbol):
        name=symbol.get('id','')
        return name.startswith('chrome-window') or name=='chrome-button' or name.startswith('flowchart-')
    artwork=[node for node in old_tree.getroot().iter() if node.tag.endswith('symbol') and retained(node)]
    window=original['families']['chrome']['window']
    inset=window['content_inset'];slices=window['nine_slice']
    config=SkinPackConfig(original['id'],**original['tokens'],
        title_height=inset['top']-inset['bottom'],padding=inset['bottom'],
        nine_slice_corner=slices['corner'],nine_slice_edge=slices['edge'])
    bake_desktop_skin_pack(config,dest,style='analogue' if original['id']=='aqua' else 'digital')
    manifest=json.loads((dest/'manifest.json').read_text())
    for name in ('window','button'):
        manifest['families']['chrome'][name]=original['families']['chrome'][name]
    if 'flowchart' in original['families']:
        manifest['families']['flowchart']=original['families']['flowchart']
    for key in ('palette','styles'):
        if key in original:manifest[key]=original[key]
    tree=ET.parse(dest/'skin-defs.svg')
    defs=next(n for n in tree.getroot().iter() if n.tag.endswith('defs'))
    for node in list(defs):
        if retained(node):defs.remove(node)
    defs.extend(artwork)
    ET.register_namespace('','http://www.w3.org/2000/svg')
    tree.write(dest/'skin-defs.svg',encoding='unicode')
    (dest/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    return validate_skin_pack(dest)


def decorate_identity(destination,name):
    """Differentiate authored appearances without pack-name branches in consumers."""
    from unchartable.skin_pack.studio_bake import rect,path,circle
    root=Path(destination);manifest=json.loads((root/'manifest.json').read_text(encoding='utf-8'))
    tree=ET.parse(root/'skin-defs.svg');defs=next(n for n in tree.getroot().iter() if n.tag.endswith('defs'))
    chrome=manifest['families']['chrome'];tokens=manifest['tokens'];surface=tokens['surface'];ink=tokens['ink'];accent=tokens['accent']
    drafting=name=='flowchart-basic';code=name=='neostudio-vscode'
    title='#dbe7f4' if drafting else '#252a34' if code else '#302940'
    manifest.setdefault('styles',{}).setdefault('window',{}).update(title_background=title,active_title_background=title)
    if drafting:manifest['styles']['window'].update(title_height=44,margin=12)
    if code:manifest['styles'].setdefault('typography',{})['menu']={'family':'monospace','size':13}
    manifest['states']['identity_art']={state:{'stroke':ink} for state in manifest['states']['chrome']}
    def replace(family,name,w,h,body,fit='stretch'):
        entries=manifest['families'][family];sid=family+'-'+name
        for node in list(defs):
            if node.get('id')==sid:defs.remove(node)
        entry={'symbol':sid,'fit':fit,'intrinsic':{'width':w,'height':h},'state_group':'identity_art'}
        entries[name]=entry
        defs.append(ET.fromstring(f'<symbol xmlns="http://www.w3.org/2000/svg" id="{sid}" viewBox="0 0 {w} {h}" preserveAspectRatio="none">{body}</symbol>'))
    if drafting:
        body=rect(0,0,64,64,surface)
        for x in range(0,64,8):body+=path(f'M{x} 0 V64 M0 {x} H64','#d2ddeb',.5)
        body+=path('M0 64 V0 H64','#a5b5ce',1)
        replace('chrome','desktop',64,64,body,'tile')
        bar=rect(0,0,320,44,title)
        for x in range(8,320,8):bar+=path(f'M{x} 44 V{38 if x%32==0 else 41}',accent)
        replace('chrome','title_bar',320,44,bar)
        replace('instrument','knob',100,100,circle(50,50,44,surface)+path('M50 5 V16 M50 84 V95 M5 50 H16 M84 50 H95',ink)+f'<circle cx="50" cy="50" r="34" fill="none" stroke="{ink}" stroke-width="1"/>')
    else:
        bar=rect(0,0,320,44,title,0 if code else 12)
        if code:bar+=rect(0,41,320,3,accent)
        else:bar+=rect(5,8,3,28,accent,1)+circle(311,22,2,'#a798d5')
        replace('chrome','title_bar',320,44,bar)
    for name in ('panel','group','tab_panel','tab','readout','text_field','numeric_field'):
        w,h=120,32
        if drafting:
            body=rect(0,0,w,h,surface)+''.join(path(f'M{x} 3 h4 M{x} 29 h4',accent) for x in range(3,114,7))+path('M0 8 V0 H8 M112 32 H120 V24',ink)
        elif code:body=rect(0,0,w,h,surface)+rect(0,0,3,h,accent)+path('M3 31 H119',ink)
        else:body=rect(0,0,w,h,'#302940',h/2 if name=='tab' else 8)+rect(2,2,w-4,h-4,surface,h/2-2 if name=='tab' else 6)+circle(8,8,2,accent)
        replace('chrome',name,w,h,body)
    ET.register_namespace('','http://www.w3.org/2000/svg')
    (root/'skin-defs.svg').write_text(ET.tostring(tree.getroot(),encoding='unicode'),encoding='utf-8',newline='\n')
    (root/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8',newline='\n')
    validate_skin_pack(root)


def main():
    for name in ("neutral","aqua","flowchart-basic"):
        upgrade_basic(ROOT/name)
    for name,(canvas,text,grid,series) in NAMED_PALETTES.items():
        write_pack(name,SkinPackConfig(name,canvas,text,series[0],selected=series[1],edge_idle=grid,edge_live=series[3],title_fill=canvas),palette=dict(canvas=canvas,text=text,grid=grid,series=list(series)))
    for name,style in OS_SKINS.items():
        surface,ink,accent,edge,title,*_=style
        write_pack(name,SkinPackConfig(name,surface,ink,accent,selected=accent,edge_idle=edge,edge_live=accent,title_fill=title,window_radius=style[-1]),os_style=style)
    decorate_identity(ROOT/'flowchart-basic','flowchart-basic')
    for name in ('studio-digital','studio-analogue'):bake_studio_skin(name,ROOT/name)
    bake_bubble_trouble(ROOT/'bubble-trouble')
    entries=[dict(id=p.name,href=p.name+'/',profile=json.loads((p/'manifest.json').read_text()).get('profile')) for p in sorted(ROOT.iterdir()) if p.is_dir() and (p/'manifest.json').is_file()]
    (ROOT/'skins.json').write_text(json.dumps(dict(schema='svg-skin-catalog/v1',skins=entries),indent=2)+'\n')

if __name__=='__main__':main()
