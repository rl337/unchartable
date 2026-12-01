"""Explicit directed topology; glyphs never create ports or DSP behaviour."""
from dataclasses import dataclass
from enum import Enum
from .components import label
from .chart_model import finite_number


class ConnectionStyle(str, Enum):
    ELECTRICAL='electrical'
    BUS='multichannel-bus'
    ACOUSTIC='acoustic'
    MUSIC='musical-events'
    CONTROL='control'
    RECORDED='recorded-value'


@dataclass(frozen=True)
class GraphPort:
    id: str
    direction: str
    label: str = ''
    kind: str = ''
    allow_multiple: bool = False

    def __post_init__(self):
        for text in (self.id,self.label,self.kind):label(text)
        if not self.id or self.direction not in ('in','out'):
            raise ValueError('Ports need an ID and in/out direction')
        if type(self.allow_multiple) is not bool:
            raise ValueError('allow_multiple must be boolean')


@dataclass(frozen=True)
class GraphNode:
    id: str
    label: str
    ports: tuple[GraphPort, ...] = ()
    symbol: str | None = None
    position: tuple[float,float] | None = None
    reference: str = ''

    def __post_init__(self):
        for text in (self.id,self.label,self.reference):label(text)
        if not self.id or not self.label:raise ValueError('Nodes need an ID and label')
        object.__setattr__(self,'ports',tuple(self.ports))
        if len({p.id for p in self.ports})!=len(self.ports):raise ValueError('Duplicate port IDs')
        if self.position is not None:
            if len(self.position)!=2:raise ValueError('Position needs x/y')
            for v in self.position:
                finite_number(v)
                if v<0:raise ValueError('Node positions must be nonnegative')
            object.__setattr__(self,'position',tuple(self.position))


@dataclass(frozen=True)
class GraphEdge:
    source: str
    source_port: str
    target: str
    target_port: str
    label: str = ''
    style: ConnectionStyle = ConnectionStyle.ELECTRICAL

    def __post_init__(self):
        object.__setattr__(self,'style',ConnectionStyle(self.style))
        label(self.label)


@dataclass(frozen=True)
class DirectedGraph:
    nodes: tuple[GraphNode,...]
    edges: tuple[GraphEdge,...]
    title: str = ''

    def __post_init__(self):
        object.__setattr__(self,'nodes',tuple(self.nodes));object.__setattr__(self,'edges',tuple(self.edges))
        label(self.title)
        if not self.nodes or len(self.nodes)>40 or len(self.edges)>100:
            raise ValueError('Use 1–40 nodes and at most 100 connections per view')
        nodes={n.id:n for n in self.nodes}
        if len(nodes)!=len(self.nodes):raise ValueError('Duplicate graph node IDs')
        if any(n.position is not None for n in self.nodes) and not all(n.position is not None for n in self.nodes):
            raise ValueError('Supply positions for every node or use automatic layout')
        incoming={}; seen=set()
        for e in self.edges:
            key=(e.source,e.source_port,e.target,e.target_port)
            if key in seen:raise ValueError('Duplicate graph edge')
            seen.add(key)
            if e.source not in nodes or e.target not in nodes:raise ValueError('Edge references an unknown node')
            ports=[]
            for node_id,port_id,direction in ((e.source,e.source_port,'out'),(e.target,e.target_port,'in')):
                port=next((p for p in nodes[node_id].ports if p.id==port_id),None)
                if port is None or port.direction!=direction:raise ValueError('Edge references a missing port or wrong direction')
                ports.append(port)
            if ports[0].kind and ports[1].kind and ports[0].kind!=ports[1].kind:
                raise ValueError('Connection payload kinds differ; show an explicit conversion node')
            target=(e.target,e.target_port)
            incoming[target]=incoming.get(target,0)+1
            if incoming[target]>1 and not ports[1].allow_multiple:
                raise ValueError('Multiple connections need an explicitly summing/merging input')

    def arrange(self, context, width, height):
        return context.graphs.build(self,width,height).items
