"""Explicit directed topology; glyphs never create ports or DSP behaviour."""
from dataclasses import dataclass
from enum import Enum
from .components import label
from .chart_model import finite_number
from .node_shapes import NodeShape


class ConnectionStyle(str, Enum):
    """Semantic connection patterns for directed edges.

    Parameters and behaviour
    ------------------------
    Use electrical, multichannel-bus, acoustic, musical-events, control or
    recorded-value. These select visual patterns, not execution behaviour.
    GraphEdge accepts either enum members or string values. A ConnectionSkin
    can decorate the route without changing topology.

    Examples
    --------
    >>> from unchartable import ConnectionStyle
    >>> ConnectionStyle.BUS.value
    'multichannel-bus'
    """
    ELECTRICAL='electrical'
    BUS='multichannel-bus'
    ACOUSTIC='acoustic'
    MUSIC='musical-events'
    CONTROL='control'
    RECORDED='recorded-value'


@dataclass(frozen=True)
class GraphPort:
    """A named input or output terminal belonging to a graph node.

    Parameters
    ----------
    id : str
        Nonempty identifier, unique within the node.
    direction : str
        Exactly 'in' or 'out'. Edges must run from an output to an input.
    label : str, default ''
        Visible terminal caption.
    kind : str, default ''
        Payload kind; nonempty kinds on connected ports must match. This is a
        validation label, not an executable type registry.
    allow_multiple : bool, default False
        Permit several incoming edges; opt in for explicit mixing/merging inputs.
    anchor, normal : optional tuples
        Normalized boundary x/y and outward cardinal unit vector. Omitting normal
        infers the side; defaults preserve shape-owned port placement.

    >>> from unchartable import GraphPort
    >>> GraphPort('mix', 'in', allow_multiple=True).direction
    'in'
    """
    id: str
    direction: str
    label: str = ''
    kind: str = ''
    allow_multiple: bool = False
    anchor: tuple[float,float] | None = None
    normal: tuple[float,float] | None = None

    def __post_init__(self):
        for text in (self.id,self.label,self.kind):label(text)
        if not self.id or self.direction not in ('in','out'):
            raise ValueError('Ports need an ID and in/out direction')
        if self.anchor is not None:
            object.__setattr__(self,'anchor',tuple(self.anchor))
            if len(self.anchor)!=2:raise ValueError('Anchor needs normalized x/y')
            for v in self.anchor:finite_number(v)
            if any(not 0<=v<=1 for v in self.anchor) or not any(v in (0,1) for v in self.anchor):raise ValueError('Anchor must lie on the normalized body boundary')
        if self.normal is not None:
            object.__setattr__(self,'normal',tuple(self.normal))
            if self.normal not in ((-1,0),(1,0),(0,-1),(0,1)):raise ValueError('Port normal must be cardinal')
            if self.anchor is None:raise ValueError('Explicit normal requires explicit anchor')
            x,y=self.anchor
            if not ((self.normal==(-1,0) and x==0) or (self.normal==(1,0) and x==1) or (self.normal==(0,-1) and y==0) or (self.normal==(0,1) and y==1)):raise ValueError('Normal must point out of its boundary')
        if type(self.allow_multiple) is not bool:
            raise ValueError('allow_multiple must be boolean')


@dataclass(frozen=True)
class GraphNode:
    """One labelled node in a DirectedGraph.

    Parameters
    ----------
    id : str
        Unique nonempty identifier used by edges.
    label : str
        Nonempty visible single-line caption.
    ports : sequence[GraphPort]
        Input/output ports with IDs unique within this node.
    symbol : str or None
        Built-in schematic symbol ID or alias; None uses a plain block.
    position : (float, float) or None
        Nonnegative scene-space position. Supply positions for every node or none.
    reference : str, default ''
        Additional visible reference caption.
    shape : NodeShape or None
        Optional node silhouette policy, for example BombNodeShape().

    >>> from unchartable import GraphNode, GraphPort
    >>> GraphNode('source', 'Source', (GraphPort('out', 'out'),)).id
    'source'
    """
    id: str
    label: str
    ports: tuple[GraphPort, ...] = ()
    symbol: str | None = None
    position: tuple[float,float] | None = None
    reference: str = ''
    shape: NodeShape | None = None

    def __post_init__(self):
        if self.shape is not None and not isinstance(self.shape,NodeShape):
            raise ValueError('Node shape must implement NodeShape')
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
    """A directed connection between two explicitly named node ports.

    Parameters
    ----------
    source, source_port : str
        Source node ID and output-port ID.
    target, target_port : str
        Target node ID and input-port ID.
    label : str, default ''
        Single-line connection caption.
    style : ConnectionStyle or str, default 'electrical'
        Semantic line style: electrical, multichannel-bus, acoustic,
        musical-events, control, or recorded-value. ConnectionSkin determines its
        visual treatment. DirectedGraph validates endpoint existence and kinds.

    >>> from unchartable import GraphEdge
    >>> GraphEdge('source', 'out', 'sink', 'in').style.value
    'electrical'
    """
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
    """A directed diagram with explicit ports and renderer-independent routing.

    Parameters
    ----------
    nodes : sequence[GraphNode]
        1–60 nodes with unique IDs. Either give every node a nonnegative position
        or leave all positions unset for automatic layout.
    edges : sequence[GraphEdge]
        Up to 120 unique directed connections. Edges reference existing output
        and input port IDs. Nonempty payload kinds must agree at both ends.
    title : str, default ''
        Single-line heading above the graph.

    Raises
    ------
    ValueError
        Duplicate/unknown nodes or ports, wrong port direction, incompatible kinds,
        mixed positioning, or multiple edges into an input without allow_multiple.

    Notes
    -----
    A symbol changes appearance, not topology or execution. No audio or workflow
    is executed. Config hooks select connection skins and graph layout policies.


    Examples
    --------
    >>> from unchartable import DirectedGraph, GraphNode, GraphPort, GraphEdge, render
    >>> chart = DirectedGraph((GraphNode('a', 'Source', (GraphPort('out', 'out'),)), GraphNode('b', 'Output', (GraphPort('in', 'in'),))), (GraphEdge('a', 'out', 'b', 'in'),))
    >>> image = render(chart)
    >>> image.media_type
    'image/svg+xml'
    >>> import xml.etree.ElementTree as ET
    >>> ET.fromstring(image.data).tag.endswith('svg')
    True
    """
    nodes: tuple[GraphNode,...]
    edges: tuple[GraphEdge,...]
    title: str = ''
    direction: str | None = None
    layout: str | None = None

    def __post_init__(self):
        object.__setattr__(self,'nodes',tuple(self.nodes));object.__setattr__(self,'edges',tuple(self.edges))
        label(self.title)
        if not self.nodes or len(self.nodes)>60 or len(self.edges)>120:
            raise ValueError('Use 1–60 nodes and at most 120 connections per view')
        if self.direction not in (None,'LR','RL','TB','BT') or self.layout not in (None,'hierarchy','network'):raise ValueError('Invalid graph layout policy')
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
