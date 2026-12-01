"""Original Submediant symbol vocabulary, rendered through shared scene primitives."""
from importlib.resources import files
import json
from .scene import Path, Text
from .schematic_style import SchematicStyle


class SchematicSymbols:
    def __init__(self):
        catalogue=json.loads(files('unchartable').joinpath('data/schematic/symbols.json').read_text())
        self._symbols={s['id']:s for s in catalogue['symbols']}
        self._aliases=catalogue['aliases']

    @property
    def ids(self):
        return tuple(self._symbols)

    def resolve(self, symbol):
        canonical=self._aliases.get(symbol,symbol)
        if canonical not in self._symbols:
            raise ValueError(f'Unknown schematic symbol: {symbol}; use an explicit block for abstraction')
        return canonical

    def geometry(self, symbol, color=None, *, style: SchematicStyle | None = None):
        if color is not None and style is not None:
            raise ValueError('Supply either a colour override or a schematic style')
        style = style or SchematicStyle(**({'foreground': color} if color is not None else {}))
        color = style.foreground
        items=self._symbols[self.resolve(symbol)]['items']
        result=[]
        for item in items:
            if 'text' in item:
                result.append(Text(item['x'],item['y'],item['text'],color,int(item['size']),item['anchor']))
            else:
                result.append(Path(tuple(tuple(c) for c in item['commands']), color if item['fill'] else None,color if item['stroke'] else None,style.stroke_width))
        return tuple(result)
