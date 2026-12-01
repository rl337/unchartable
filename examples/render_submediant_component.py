"""Render a real Submediant cello string component without running DSP.

Run from this checkout with a sibling ../submediant source checkout. The
example imports Submediant's real model classes but reconstructs the cello
string component topology without invoking its audio stack.
"""
from pathlib import Path
from pyiv import get_injector
from unchartable import Figure, FigureService, ChartConfig, component_graph, ConnectionStyle
# Load only the real model modules; Submediant's package initializer starts its
# full audio stack, which is intentionally outside this rendering example.
import sys
from types import ModuleType
if 'submediant' not in sys.modules:
    package = ModuleType('submediant')
    source = Path(__file__).resolve().parents[2] / 'submediant/src/submediant'
    if not (source / 'component_model.py').is_file():
        raise SystemExit(f'Submediant source checkout required at {source}')
    package.__path__ = [str(source)]
    sys.modules['submediant'] = package
from submediant.component_model import ComponentDefinition, Port, PortKind, Direction, InternalConnection, InternalEndpoint


def main():
    # These are actual Submediant model classes and the string voice topology
    # used in BowedInstrumentDefinition.string_component.
    notes=lambda:Port('notes',PortKind.PERFORMANCE,Direction.INPUT)
    audio_in=lambda:Port('in',PortKind.AUDIO,Direction.INPUT,summing=True)
    audio_out=lambda name='out':Port(name,PortKind.AUDIO,Direction.OUTPUT)
    harmonic=ComponentDefinition('harmonic','Harmonic string source',(notes(),audio_out()),generator=True)
    contact=ComponentDefinition('contact','Bow contact noise',(notes(),audio_out()),generator=True)
    mix=ComponentDefinition('mix','String mix',(audio_in(),audio_out()))
    wire=lambda a,p,b,q:InternalConnection(InternalEndpoint(a,p),InternalEndpoint(b,q))
    component=ComponentDefinition('string','Bowed string',(notes(),audio_out(),audio_out('pitched'),audio_out('bite')),
        (harmonic,contact,mix),(
            wire(None,'notes','harmonic','notes'),wire(None,'notes','contact','notes'),
            wire('harmonic','out',None,'pitched'),wire('contact','out',None,'bite'),
            wire('harmonic','out','mix','in'),wire('contact','out','mix','in'),wire('mix','out',None,'out')))
    graph=component_graph(component,symbols={'harmonic':'generator-sine','contact':'generator-noise','mix':'processor-mixer'},
        connection_styles=(ConnectionStyle.MUSIC,ConnectionStyle.MUSIC,*([ConnectionStyle.ELECTRICAL]*5)))
    out=Path('build/audio-graphs');out.mkdir(parents=True,exist_ok=True)
    result=get_injector(ChartConfig).inject(FigureService).render(Figure(graph,1800,900,padding=16))
    (out/'submediant-string.svg').write_bytes(result.data)
    print(out/'submediant-string.svg')

if __name__=='__main__':main()
