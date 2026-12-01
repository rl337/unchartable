"""Original Submediant symbol vocabulary, rendered through shared scene primitives."""
from importlib.resources import files
import json
from .scene import Path, Text
from .schematic_style import SchematicStyle


class SchematicSymbols:
    """Catalogue of bundled vector symbols for schematic GraphNode objects.

    Construct with no arguments. ids returns canonical symbol names; resolve(name)
    accepts a canonical name or a bundled alias and returns the canonical name.
    Unknown names raise ValueError. To show a generic abstraction use a node with
    symbol=None rather than inventing an unknown ID.

    geometry(name, color=None, *, style=None) returns local scene primitives.
    Specify either a six-digit hex foreground colour or a SchematicStyle, not both.
    Normally GraphLayout handles symbol geometry when you set GraphNode.symbol.

    >>> from unchartable import SchematicSymbols
    >>> symbols = SchematicSymbols()
    >>> 'generator-sine' in symbols.ids
    True
    >>> bool(symbols.geometry('generator-sine'))
    True
    """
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
