"""Original Submediant glyphs on reusable directed graphs; no DSP is executed."""
from pathlib import Path
from pyiv import get_injector
from unchartable import (
    DirectedGraph, GraphNode as Node, GraphPort as Port, GraphEdge as Edge,
    Figure, FigureService, ChartConfig, PillowChartConfig, Grid, SchematicSymbols,
)
from unchartable.scene import Group, Text


def studio_graph():
    return DirectedGraph((
        Node('violin','Violin',(Port('sound','out','sound','acoustic'),),'violin'),
        Node('cello','Cello',(Port('sound','out','sound','acoustic'),),'cello'),
        Node('mic-v','Violin microphone',(Port('sound','in','sound','acoustic'),Port('audio','out','mono','audio')),'recording-mic'),
        Node('mic-c','Cello microphone',(Port('sound','in','sound','acoustic'),Port('audio','out','mono','audio')),'recording-mic'),
        Node('mix','Stereo mixer',(Port('v','in','violin','audio'),Port('c','in','cello','audio'),Port('bus','out','L / R','stereo')),'processor-mixer'),
        Node('comp','Bus compressor',(Port('bus','in','L / R','stereo'),Port('out','out','L / R','stereo')),'processor-compressor'),
        Node('master','Recorded master',(Port('in','in','L / R','stereo'),),'output-master'),
    ),(
        Edge('violin','sound','mic-v','sound','1.2 m','acoustic'),
        Edge('cello','sound','mic-c','sound','0.8 m','acoustic'),
        Edge('mic-v','audio','mix','v','mono'),Edge('mic-c','audio','mix','c','mono'),
        Edge('mix','bus','comp','bus','2 ch','multichannel-bus'),
        Edge('comp','out','master','in','take 01','recorded-value'),
    ),'Recording schematic / explicit signal paths')


def synth_graph():
    return DirectedGraph((
        Node('events','Note events',(Port('notes','out','notes','music'),),'control-music'),
        Node('osc','Sine oscillator',(Port('notes','in','notes','music'),Port('out','out','wave','audio')),'generator-sine'),
        Node('env','Envelope',(Port('notes','in','notes','music'),Port('gain','out','gain','control')),'internal-envelope'),
        Node('vca','Gain stage',(Port('wave','in','wave','audio'),Port('gain','in','gain','control'),Port('out','out','audio','audio')),'internal-gain'),
        Node('out','Monitor',(Port('in','in','audio','audio'),),'output-speaker'),
    ),(
        Edge('events','notes','osc','notes','notes','musical-events'),
        Edge('events','notes','env','notes','notes','musical-events'),
        Edge('osc','out','vca','wave'),Edge('env','gain','vca','gain','gain','control'),
        Edge('vca','out','out','in'),
    ),'Synthesizer / musical events, control and audio')


class Glyph:
    def __init__(self,name):self.name=name
    def arrange(self,context,width,height):
        symbols=context.graphs.symbols
        caption=self.name.replace('instrument-','').replace('measurement-','meter-')
        return (Group(symbols.geometry(self.name,style=context.skin.schematic_style()),(width-64)/2,8),Text(width/2,84,caption,context.skin.ink,11,'middle'))


def main():
    out=Path('build/audio-graphs');out.mkdir(parents=True,exist_ok=True)
    figures=(('studio',Figure(studio_graph(),1600,700,padding=16)),
             ('synth',Figure(synth_graph(),1300,700,padding=16)),
             ('symbols',Figure(Grid(tuple(Glyph(name) for name in SchematicSymbols().ids),columns=6,gap=8),1500,1200,'#ffffff',16)))
    for name,figure in figures:
        for config,extension in ((ChartConfig,'svg'),(PillowChartConfig,'png')):
            result=get_injector(config).inject(FigureService).render(figure)
            (out/f'{name}.{extension}').write_bytes(result.data)
            print(out/f'{name}.{extension}')


if __name__=='__main__':main()
