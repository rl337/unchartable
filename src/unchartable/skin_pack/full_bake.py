"""Bake distributable complete desktop/instrument packs with authored SVG parts."""
from pathlib import Path
from dataclasses import replace
import json
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape
from .bake import bake_svg_skin_pack
from .catalogue import PROFILE, CHROME, INSTRUMENTS, STATES
from .model import SkinPackConfig
from .validate import validate_skin_pack


def bake_desktop_skin_pack(config: SkinPackConfig, destination: str | Path, *, style='digital'):
    """Emit a complete desktop-instruments-v1 directory; style is digital or analogue.

    Both packs share semantic names and states. Geometry and material artwork
    differ. The returned manifest has passed the ordinary conformance validator.
    No runtime dependency on the baker remains in the distributable directory.

    >>> import tempfile
    >>> with tempfile.TemporaryDirectory() as directory:
    ...     manifest = bake_desktop_skin_pack(SkinPackConfig('example', '#ffffff', '#111111', '#4488aa'), directory)
    ...     print(manifest.profile)
    desktop-instruments-v1
    """
    if style not in ('digital', 'analogue'):
        raise ValueError('style must be digital or analogue')
    config=replace(config, title_fill=config.title_fill or config.surface)
    root=Path(destination)
    bake_svg_skin_pack(config,root,profile='biscuitbox-desktop-v1')
    data=json.loads((root/'manifest.json').read_text())
    svg=(root/'skin-defs.svg').read_text()
    symbols=[]
    for family,names in (('chrome',CHROME),('instrument',INSTRUMENTS)):
        entries=data['families'].setdefault(family,{})
        for name in names:
            if name in entries: continue
            width,height=(32,32) if name in ('title_close','title_minimize','title_maximize','title_restore') else (100,100) if name in ('knob','gauge','dial_pointer','gauge_pointer','lamp','socket','plug','pointer') else (120,32)
            entries[name]={'symbol':f'{family}-{name}','fit':'stretch','intrinsic':{'width':width,'height':height},'min_width':1,'min_height':1}
            art=_art(name,config,style,width,height)
            symbols.append(f'<symbol id="{family}-{name}" viewBox="0 0 {width} {height}" preserveAspectRatio="none">{art}</symbol>')
    for name in ('checkbox','radio','toggle'):
        entry=data['families']['chrome'][name]
        normal_id=f'chrome-{name}-normal'
        if name=='radio':
            off=f'<circle cx="16" cy="16" r="12" fill="{config.surface}" stroke="{config.ink}"/>'
        elif name=='toggle':
            off=f'<rect x="1" y="1" width="118" height="30" rx="12" fill="{config.surface}" stroke="{config.ink}"/><circle cx="96" cy="16" r="11" fill="{config.edge_idle}"/>'
        else:
            off=f'<rect x="2" y="2" width="28" height="28" rx="3" fill="{config.surface}" stroke="{config.ink}"/>'
        symbols.append(f'<symbol id="{normal_id}" viewBox="0 0 120 32" preserveAspectRatio="none">{off}</symbol>')
        entry['state_symbols']={'checked':entry['symbol'],'normal':normal_id}
        if name in ('checkbox','radio'):
            # Square native controls retain square geometry in both loaders.
            entry['intrinsic']={'width':32,'height':32}
    data['profile']=PROFILE
    # Only state-sensitive parts carry explicit fill/stroke; the loader applies these per instance.
    paints={
        'normal':config.surface,'hover':config.selected,'pressed':config.accent,
        'focused':config.selected,'disabled':config.edge_idle,'selected':config.selected,
        'checked':config.accent,'unavailable':config.edge_idle,'active':config.edge_live,
        'inactive':config.surface,'connected':config.edge_live,'disconnected':config.edge_idle,
    }
    data['states']={family:{state:{'fill':paints[state],'stroke':config.ink} for state in STATES} for family in ('chrome','instrument')}
    authored=svg.replace('</defs>','\n'.join(symbols)+'\n</defs>')
    tree=ET.fromstring(authored)
    for node in tree.iter():
        if node.get('stroke') not in (None,'none'):node.set('vector-effect','non-scaling-stroke')
        if node.get('id') in ('chrome-checkbox','chrome-checkbox-normal','chrome-radio','chrome-radio-normal'):
            node.set('viewBox','0 0 32 32')
    ET.register_namespace('', 'http://www.w3.org/2000/svg')
    (root/'skin-defs.svg').write_text(ET.tostring(tree,encoding='unicode'), encoding="utf-8", newline="\n")
    (root/'manifest.json').write_text(json.dumps(data,indent=2)+'\n', encoding="utf-8", newline="\n")
    (root/'LICENSE').write_text('MIT License\n\nCopyright (c) 2026 Richard Lee\n\nPermission is hereby granted, free of charge, to any person obtaining a copy\nof this software and associated documentation files (the "Software"), to deal\nin the Software without restriction, including without limitation the rights\nto use, copy, modify, merge, publish, distribute, sublicense, and/or sell\ncopies of the Software, and to permit persons to whom the Software is\nfurnished to do so, subject to the following conditions:\n\nThe above copyright notice and this permission notice shall be included in all\ncopies or substantial portions of the Software.\n\nTHE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR\nIMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,\nFITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE\nAUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER\nLIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,\nOUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE\nSOFTWARE.\n', encoding="utf-8", newline="\n")
    return validate_skin_pack(root)


def _art(name,c,style,w,h):
    ink,edge,accent,surface=c.ink,c.edge_idle,c.accent,c.surface
    radius=0 if style=='digital' else 2
    panel=f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="{radius}" fill="{surface}" stroke="{edge}"/>'
    if style=='analogue':
        panel+=f'<path d="M5 {h-5} H{w-5}" fill="none" stroke="{ink}" opacity="0.3"/>'
    def path(d,fill='none',stroke=ink):return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>'
    if name in ('knob','gauge'):
        art=f'<circle cx="50" cy="50" r="44" fill="{surface}" stroke="{edge}" stroke-width="3"/>'
        if style=='analogue': art+=f'<circle cx="50" cy="50" r="35" fill="{surface}" stroke="{ink}"/>'
        for x,y in ((20,78),(8,50),(20,22),(50,8),(80,22),(92,50),(80,78)):
            art+=f'<circle cx="{x}" cy="{y}" r="2" fill="{ink}"/>'
        return art
    if name in ('dial_pointer','gauge_pointer'):
        return path('M47 52 L50 12 L53 52 Z',accent,ink)
    if name in ('lamp','socket','plug'):
        return f'<circle cx="50" cy="50" r="35" fill="{edge}" stroke="{ink}" stroke-width="3"/><circle cx="50" cy="50" r="24" fill="{accent if name=="lamp" else ink}"/>'
    if name=='pointer': return path('M10 5 L10 80 L30 60 L48 92 L60 84 L42 54 L72 54 Z',ink,surface)
    if name in ('title_close','title_minimize','title_maximize','title_restore'):
        glyph={'title_close':'M6 8 L26 24 M26 8 L6 24','title_minimize':'M4 23 H28','title_maximize':'M4 8 H28 V24 H4 Z','title_restore':'M10 6 H28 V22 H10 Z M4 12 H22 V28 H4 Z'}[name]
        return panel+path(glyph)
    if name in ('checkbox','radio','toggle'):
        if name=='radio': return f'<circle cx="16" cy="16" r="12" fill="{surface}" stroke="{ink}"/><circle cx="16" cy="16" r="6" fill="{accent}"/>'
        if name=='toggle':return panel+f'<circle cx="24" cy="16" r="11" fill="{accent}"/>'
        return f'<rect x="2" y="2" width="28" height="28" rx="3" fill="{surface}" stroke="{ink}"/>'+path('M8 16 L14 23 L26 8')
    if name in ('slider_track','scrollbar_track','meter_track'): return panel+path('M8 16 H112',stroke=edge)
    if name in ('slider_thumb','scrollbar_thumb','splitter'):return panel+path('M56 8 V24 M64 8 V24')
    if name in ('meter_fill','segment','progress','legend_swatch','selection'):return f'<rect x="2" y="2" width="116" height="28" rx="{radius}" fill="{accent}"/>'
    if name in ('meter_peak','caret'):return f'<rect x="58" y="2" width="4" height="28" fill="{ink}"/>'
    if name in ('dropdown','tree_expander','scrollbar_arrow','detent'):return panel+path('M50 12 L60 22 L70 12',accent)
    if name=='stepper':return panel+path('M24 16 H44 M34 6 V26 M78 16 H98')
    if name in ('menu_separator','resize_grip'):return path('M8 16 H112' if name=='menu_separator' else 'M90 28 L116 2 M102 28 L116 14')
    if name=='focus_ring':return f'<rect x="2" y="2" width="116" height="28" rx="{radius}" fill="none" stroke="{accent}" stroke-width="2"/>'
    if name in ('readout','numeric_field','text_field','text_area','plot_frame'):
        return f'<rect x="1" y="1" width="118" height="30" rx="{radius}" fill="{surface}" stroke="{ink}" stroke-width="2"/>'
    return panel
