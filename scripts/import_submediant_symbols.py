"""Normalize the user's original Submediant glyphs to renderer-independent geometry.

Usage: python scripts/import_submediant_symbols.py /path/to/submediant
This is a development migration tool, not a runtime Submediant dependency.
"""
import hashlib
import json
from pathlib import Path
import sys
import math
from xml.etree import ElementTree as ET
from fontTools.svgLib.path import parse_path
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.transformPen import TransformPen


def convert(source):
    catalogue = json.loads((source/'catalog.json').read_text())
    svg = (source/'symbols.svg').read_bytes()
    definitions = {e.attrib['id']: e for e in ET.fromstring(svg).iter() if e.tag.endswith('symbol')}
    def glyph(name, seen=()):
        if name in seen: raise ValueError('Recursive glyph reference')
        result=[]
        for e in definitions[name]:
            tag=e.tag.split('}')[-1]; a=e.attrib
            number=lambda k, default=0:float(a.get(k,default))
            if tag=='use':
                result.extend(glyph(a['href'][1:],(*seen,name)));continue
            if tag=='text':
                result.append(dict(text=e.text,x=number('x'),y=number('y')-number('font-size')*.8,size=number('font-size'),anchor=a.get('text-anchor','start')));continue
            d=None
            if tag=='path':d=a['d']
            elif tag=='rect':
                x,y,w,h=map(number,('x','y','width','height'));r=min(number('rx'),w/2,h/2)
                d=f'M{x+r} {y} H{x+w-r} Q{x+w} {y} {x+w} {y+r} V{y+h-r} Q{x+w} {y+h} {x+w-r} {y+h} H{x+r} Q{x} {y+h} {x} {y+h-r} V{y+r} Q{x} {y} {x+r} {y} Z'
            elif tag in ('circle','ellipse'):
                x,y=number('cx'),number('cy');rx=number('r') if tag=='circle' else number('rx');ry=number('r') if tag=='circle' else number('ry')
                d=f'M{x+rx} {y} A{rx} {ry} 0 1 0 {x-rx} {y} A{rx} {ry} 0 1 0 {x+rx} {y} Z'
            elif tag=='polyline':d='M'+' L'.join(a['points'].split())
            else:raise ValueError(f'Unsupported glyph element: {tag}')
            pen=RecordingPen();target=pen
            if 'transform' in a:
                if a['transform']!='rotate(35 32 32)':raise ValueError('Unexpected source transform')
                c,s=math.cos(math.radians(35)),math.sin(math.radians(35))
                target=TransformPen(pen,(c,s,-s,c,32-32*c+32*s,32-32*s-32*c))
            parse_path(d,target)
            commands=[]
            for op,points in pen.value:
                if op=='endPath':continue
                commands.append(({'moveTo':'M','lineTo':'L','curveTo':'C','qCurveTo':'Q','closePath':'Z'}[op],*(v for point in points for v in point)))
            result.append(dict(commands=commands,fill=a.get('fill','none')!='none',stroke=a.get('stroke','currentColor')!='none'))
        return result
    entries=[dict(**entry,items=glyph(entry['id'])) for entry in catalogue['symbols']]
    return dict(provenance=catalogue['provenance'],source='rl337/submediant src/submediant/data/schematic',
                source_sha256=hashlib.sha256(svg).hexdigest(),symbols=entries,aliases=catalogue['aliases'])


if __name__=='__main__':
    output=Path('src/unchartable/data/schematic/symbols.json')
    output.write_text(json.dumps(convert(Path(sys.argv[1])/'src/submediant/data/schematic'),indent=2)+'\n')
