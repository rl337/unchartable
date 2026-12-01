"""Structural adapter for Submediant ComponentDefinition, without importing DSP."""
from .directed_graph import DirectedGraph, GraphNode, GraphPort, GraphEdge, ConnectionStyle


def component_graph(component, *, symbols=None, connection_styles=None):
    """Show one component boundary and its immediate children.

    symbols maps actual child IDs to glyph IDs. Absent mappings are explicit
    labelled blocks. connection_styles follows component.connections order;
    omission means plain electrical presentation, not an inferred payload cast.
    Child internals are abstracted, never claimed as visible or executed.
    """
    symbols={} if symbols is None else dict(symbols)
    children=tuple(component.children);connections=tuple(component.connections)
    unknown=set(symbols)-{child.id for child in children}
    if unknown:raise ValueError(f'Symbol map references unknown children: {sorted(unknown)}')
    styles=tuple(connection_styles) if connection_styles is not None else (ConnectionStyle.ELECTRICAL,)*len(connections)
    if len(styles)!=len(connections):raise ValueError('Supply one connection style per actual connection')
    value=lambda enum:getattr(enum,'value',enum)
    nodes=[]
    for direction,boundary in (('in','@inputs'),('out','@outputs')):
        ports=tuple(GraphPort(p.id,'out' if direction=='in' else 'in',p.id,value(p.kind),getattr(p,'summing',False) if direction=='out' else False) for p in component.ports if value(p.direction)==direction)
        if ports:nodes.append(GraphNode(boundary,'Inputs' if direction=='in' else 'Outputs',ports,reference=component.id))
    for child in children:
        if child.id in ('@inputs','@outputs'):raise ValueError('Child ID conflicts with a boundary node')
        ports=tuple(GraphPort(p.id,value(p.direction),p.id,value(p.kind),getattr(p,'summing',False)) for p in child.ports)
        nodes.append(GraphNode(child.id,child.label,ports,symbols.get(child.id),reference=f'{component.id}/{child.id}'))
    edges=tuple(GraphEdge(c.source.child or '@inputs',c.source.port,c.target.child or '@outputs',c.target.port,style=style) for c,style in zip(connections,styles))
    return DirectedGraph(tuple(nodes),edges,component.label)
