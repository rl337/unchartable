"""Typed diagram contracts over shared node geometry and graph routing."""
from dataclasses import dataclass
from .components import label
from .chart_model import finite_number

KINDS = ('class','interface','provider','process','decision','terminator','input','subroutine','source','processor','mixer','output','display')
RELATIONS = ('inheritance','implementation','dependency','binding','provision','association','composition','flow','signal','observation')


@dataclass(frozen=True)
class DiagramNode:
    """A measured type card, flowchart node or signal stage.

    id/label are nonempty strings; kind selects a supported semantic node type.
    fields/methods are measured single-line members on software cards. abstract
    selected paints the skin selection border without changing node geometry.
    abstract applies only to classes; scope/qualifier only to providers. Optional position
    is a nonnegative (x,y) in the diagram viewport; use all explicit or all auto.

    >>> from unchartable import DiagramNode
    >>> DiagramNode('base','Base',abstract=True).kind
    'class'
    """
    id: str
    label: str
    kind: str = 'class'
    fields: tuple[str,...] = ()
    methods: tuple[str,...] = ()
    abstract: bool = False
    scope: str = ''
    qualifier: str = ''
    position: tuple[float,float] | None = None
    shape: str | None = None
    selected: bool = False

    def __post_init__(self):
        if type(self.selected) is not bool:raise ValueError('selected must be boolean')
        object.__setattr__(self,'fields',tuple(self.fields)); object.__setattr__(self,'methods',tuple(self.methods))
        for text in (self.id,self.label,self.scope,self.qualifier,*self.fields,*self.methods): label(text)
        if not self.id or not self.label or self.kind not in KINDS: raise ValueError('Node needs ID, label and supported kind')
        if len(self.fields)+len(self.methods)>30: raise ValueError('Use at most 30 members per card')
        if type(self.abstract) is not bool or self.abstract and self.kind!='class': raise ValueError('abstract applies only to class cards')
        if (self.scope or self.qualifier) and self.kind!='provider': raise ValueError('scope/qualifier apply only to provider cards')
        if (self.fields or self.methods) and self.kind not in ('class','interface','provider'): raise ValueError('Members require software cards')
        if self.shape is not None and (self.shape not in ('process','decision','terminator','input','subroutine') or self.kind in ('class','interface','provider')): raise ValueError('Shape overrides require flow or signal nodes')
        if self.position is not None:
            object.__setattr__(self,'position',tuple(self.position))
            if len(self.position)!=2: raise ValueError('Position needs x/y')
            for v in self.position:
                finite_number(v)
                if v<0: raise ValueError('Position must be nonnegative')


@dataclass(frozen=True)
class DiagramEdge:
    """A semantic source→target relationship, independent of placement order.

    relation is inheritance, implementation, dependency, binding, provision,
    association, composition, flow, signal or observation. TypedDiagram checks
    document and endpoint roles. Optional label is measured into clear space.

    >>> from unchartable import DiagramEdge
    >>> DiagramEdge('child','base','inheritance').target
    'base'
    """
    source: str
    target: str
    relation: str = 'association'
    label: str = ''

    def __post_init__(self):
        for text in (self.source,self.target,self.label): label(text)
        if self.relation not in RELATIONS: raise ValueError('Unknown diagram relationship')
        if self.source==self.target: raise ValueError('Self relationships need a separate expanded view')


@dataclass(frozen=True)
class DiagramGroup:
    """A flat named containment set; groups never imply ownership relations.

    nodes is a nonempty unique sequence of node IDs. TypedDiagram rejects nested
    or overlapping membership and fits a boundary around measured members. The
    label is reserved as a routing obstacle, rather than painted over connectors.

    >>> from unchartable import DiagramGroup
    >>> DiagramGroup('g','Workers',('a','b')).nodes
    ('a', 'b')
    """
    id: str
    label: str
    nodes: tuple[str,...]

    def __post_init__(self):
        label(self.id);label(self.label)
        object.__setattr__(self,'nodes',tuple(self.nodes))
        if not self.id or not self.label or not self.nodes or len(set(self.nodes))!=len(self.nodes): raise ValueError('Containment needs unique members, ID and label')


@dataclass(frozen=True)
class DiagramRegion(DiagramGroup):
    """One of 2–6 disjoint diagram regions, arranged paired or radially.

    Every node must belong to exactly one region. label_angle is a finite number
    in degrees; rotated outline labels participate in bounds and routing checks.
    With paired-dotted boundary styling, label_angle=0 selects alignment along
    the owning boundary; nonzero angles override that alignment. Regions are
    spatial boundaries, not executable or ownership relationships.

    >>> from unchartable import DiagramRegion
    >>> DiagramRegion('r','Boundary',('a',),label_angle=90).label_angle
    90
    """
    label_angle: float = 0

    def __post_init__(self):
        super().__post_init__(); finite_number(self.label_angle)


@dataclass(frozen=True)
class TypedDiagram:
    """Validated software, injection, signal or flow diagrams on shared routing.

    kind is class, injection, signal or flow. Use 1–60 nodes, at most 120 edges,
    up to 12 flat groups and/or 2–6 exhaustive regions (paired/radial layout).
    Each group must stay inside one region; region_orientation controls paired
    cells independently of direction. direction is LR/RL/TB/BT; layout selects
    hierarchy/network. show_relation_labels may hide implicit relationship names.
    boundary_style is outline (closed solid regions/groups) or paired-dotted
    (two owner-coloured dotted strokes per divider, dotted groups and headings
    placed on their own boundary side). Colours and widths follow the skin.
    Automatic placement uses semantic hierarchy without reversing arrow meaning;
    cyclic flow/signal/association documents support automatic SCC placement;
    inheritance cycles remain invalid. Signal displays observe exactly
    one sound stage and have no outgoing edges. Cramped views fail explicitly.

    >>> from unchartable import TypedDiagram, DiagramNode, DiagramEdge, render
    >>> model = TypedDiagram((DiagramNode('base','Base'),DiagramNode('child','Child')), (DiagramEdge('child','base','inheritance'),))
    >>> render(model).media_type
    'image/svg+xml'
    """
    nodes: tuple[DiagramNode,...]
    edges: tuple[DiagramEdge,...] = ()
    kind: str = 'class'
    title: str = ''
    groups: tuple[DiagramGroup,...] = ()
    regions: tuple[DiagramRegion,...] = ()
    region_layout: str = 'paired'
    region_orientation: str = 'horizontal'
    direction: str | None = None
    layout: str | None = None
    show_relation_labels: bool = True
    boundary_style: str = 'outline'

    def __post_init__(self):
        if self.boundary_style not in ('outline','paired-dotted'):raise ValueError('Boundary style must be outline or paired-dotted')
        for name in ('nodes','edges','groups','regions'): object.__setattr__(self,name,tuple(getattr(self,name)))
        label(self.title)
        permitted={'class':{'class','interface'},'injection':{'class','interface','provider'},'signal':{'source','processor','mixer','output','display'},'flow':{'process','decision','terminator','input','subroutine'}}
        if self.kind not in permitted or not 1<=len(self.nodes)<=60 or len(self.edges)>120: raise ValueError('Diagram needs supported kind, 1–60 nodes and at most 120 edges')
        nodes={n.id:n for n in self.nodes}
        if len(nodes)!=len(self.nodes) or any(n.kind not in permitted[self.kind] for n in self.nodes): raise ValueError('Duplicate node IDs or node kind mismatches document')
        if any(n.position is not None for n in self.nodes) and not all(n.position is not None for n in self.nodes): raise ValueError('Give all positions or use automatic layout')
        types={'class','interface'}
        rules={'inheritance':(types,types),'implementation':({'class'},{'interface'}),'dependency':({'class','interface','provider'},types),'binding':(types,{'class','provider'}),'provision':({'provider'},types),'association':(types,types),'composition':(types,types)}
        allowed={'class':{'inheritance','implementation','dependency','association','composition'},'injection':{'dependency','binding','provision','implementation'},'signal':{'signal','observation'},'flow':{'flow'}}[self.kind]
        seen=set()
        for e in self.edges:
            key=(e.source,e.target,e.relation)
            if key in seen or e.source not in nodes or e.target not in nodes: raise ValueError('Duplicate edge or unknown endpoint')
            seen.add(key)
            if e.relation not in allowed: raise ValueError('Relationship mismatches diagram kind')
            a,b=nodes[e.source].kind,nodes[e.target].kind
            if e.relation in rules:
                sources,targets=rules[e.relation]
                if a not in sources or b not in targets or e.relation=='inheritance' and a!=b: raise ValueError('Relationship has invalid endpoint roles')
            if self.kind=='signal' and (a=='display' or (e.relation=='observation')!=(b=='display')): raise ValueError('Observation must connect a sound stage to a terminal display')
        if self.kind=='signal':
            for n in self.nodes:
                if n.kind=='display' and sum(e.target==n.id and e.relation=='observation' for e in self.edges)!=1: raise ValueError('Each display must observe exactly one sound stage')
        if len(self.groups)>12 or self.regions and not 2<=len(self.regions)<=6: raise ValueError('Use up to 12 groups or 2–6 regions')
        if self.region_layout not in ('paired','radial'): raise ValueError('Region layout must be paired or radial')
        if self.direction not in (None,'LR','RL','TB','BT') or self.layout not in (None,'hierarchy','network') or self.region_orientation not in ('horizontal','vertical') or type(self.show_relation_labels) is not bool:raise ValueError('Invalid diagram layout policy')
        ids=set(nodes)
        for collection in (self.groups,self.regions):
            members=set()
            for group in collection:
                if group.id in ids or any(n not in nodes or n in members for n in group.nodes):raise ValueError('Containment IDs/members must be unique existing nodes')
                ids.add(group.id);members.update(group.nodes)
            if collection is self.regions and self.regions and members!=set(nodes):raise ValueError('Regions must partition every node exactly once')
        for group in self.groups:
            if self.regions and not any(set(group.nodes)<=set(r.nodes) for r in self.regions):raise ValueError('Groups cannot span regions')
        inheritance=[(e.source,e.target) for e in self.edges if e.relation in ('inheritance','implementation')]
        from .layout_policy import ranks
        if inheritance:
            # Reject semantic type cycles even when explicit positions are given.
            pending=set(nodes)
            while pending:
                ready={n for n in pending if not any(a==n and b in pending for a,b in inheritance)}
                if not ready:raise ValueError('Inheritance relationships cannot be cyclic')
                pending-=ready
        if self.regions and any(n.position is not None for n in self.nodes): raise ValueError('Region layout owns positions; omit explicit node positions')

    def arrange(self, context, width, height):
        from .typed_diagram_layout import build_typed
        return build_typed(self, context.graphs, width, height).items
