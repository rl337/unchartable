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

ROOT=Path(__file__).resolve().parents[1]/'src/unchartable/data/skins'
# id: surface, ink, accent, border, title, desktop, menu, dock, corner
OS_SKINS={
 'neostudio-macos':('#252830','#d4d4d4','#007acc','#393d47','#2d2d30','#536277','#f1f2f4','#d9e0e4',12),
 'neostudio-linux':('#111417','#d9dee3','#c7f0bd','#68717a','#303840','#263238','#161b20','#303840',10),
 'neostudio-vscode':('#1e1e1e','#c9cbd0','#007acc','#555b66','#2d2d30','#536277','#f1f2f4','#d9e0e4',12),
 'neostudio-lm-studio':('#1d1f24','#c9cbd0','#715bc8','#555b66','#2c3038','#536277','#f1f2f4','#d9e0e4',12),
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
        if name!='neostudio-linux':
            for part,color in (('title_close','#ff5f57'),('title_minimize','#febc2e'),('title_maximize','#28c840')):
                symbol=symbols['chrome-'+part]
                for child in list(symbol):symbol.remove(child)
                ET.SubElement(symbol,'{http://www.w3.org/2000/svg}circle',{'cx':'16','cy':'16','r':'7','fill':color,'stroke':config.edge_idle,'stroke-width':'1.5','vector-effect':'non-scaling-stroke'})
        ET.register_namespace('','http://www.w3.org/2000/svg');tree.write(dest/'skin-defs.svg',encoding='unicode')
    (dest/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    validate_skin_pack(dest)


def main():
    for name,(canvas,text,grid,series) in NAMED_PALETTES.items():
        write_pack(name,SkinPackConfig(name,canvas,text,series[0],selected=series[1],edge_idle=grid,edge_live=series[3],title_fill=canvas),palette=dict(canvas=canvas,text=text,grid=grid,series=list(series)))
    for name,style in OS_SKINS.items():
        surface,ink,accent,edge,title,*_=style
        write_pack(name,SkinPackConfig(name,surface,ink,accent,selected=accent,edge_idle=edge,edge_live=accent,title_fill=title,window_radius=style[-1]),os_style=style)
    bake_bubble_trouble(ROOT/'bubble-trouble')
    entries=[dict(id=p.name,href=p.name+'/',profile=json.loads((p/'manifest.json').read_text()).get('profile')) for p in sorted(ROOT.iterdir()) if p.is_dir() and (p/'manifest.json').is_file()]
    (ROOT/'skins.json').write_text(json.dumps(dict(schema='svg-skin-catalog/v1',skins=entries),indent=2)+'\n')

if __name__=='__main__':main()
