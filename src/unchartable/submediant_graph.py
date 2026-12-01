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


_STUDIO_SYMBOLS = {
    'cello': 'instrument-bowed-strings', 'violin': 'instrument-bowed-strings',
    'viola': 'instrument-bowed-strings', 'guitar': 'instrument-plucked-strings',
    'simple-electric-guitar': 'instrument-plucked-strings',
    'cedar-electric-guitar': 'instrument-plucked-strings',
    'cedar-bass': 'instrument-plucked-strings',
    'solid-wood-bass': 'instrument-plucked-strings',
    'ukulele': 'instrument-plucked-strings', 'xylophone': 'instrument-mallet',
    'marimba': 'instrument-mallet', 'drum-kit': 'instrument-drum',
    'rock-drum-kit': 'instrument-drum', 'microphone': 'recording-mic',
    'room-microphone': 'recording-mic', 'mixer': 'processor-mixer',
    'stereo-mixer': 'processor-mixer', 'channel-mixer': 'processor-mixer',
    'amp': 'processor-amp', 'guitar-amp': 'processor-amp',
    'bass-amp': 'processor-amp', 'room': 'recording-room',
}


def studio_graph(studio, *, symbols=None, connection_styles=None, acoustic_labels=False):
    """Project a validated Submediant equipment studio's exposed signal flow.

    ``studio.routing`` includes derived acoustic microphone arrivals. Unknown
    device kinds stay labelled blocks. Overrides map device IDs to catalogue IDs;
    styles map (source device, source port, target device, target port) to styles.
    """
    from .schematic_symbols import SchematicSymbols
    symbols = {} if symbols is None else dict(symbols)
    connection_styles = {} if connection_styles is None else dict(connection_styles)
    devices = tuple(studio.devices)
    ids = {device.id for device in devices}
    if len(ids) != len(devices) or set(symbols) - ids:
        raise ValueError('Studio symbol overrides need unique known device IDs')
    value = lambda enum: getattr(enum, 'value', enum)
    catalogue = SchematicSymbols()
    nodes = []
    for device in devices:
        component = device.component
        ports = tuple(GraphPort(port.id, value(port.direction), port.id,
                                value(port.kind), getattr(port, 'summing', False))
                      for port in component.ports if value(port.kind) in ('audio', 'acoustic'))
        symbol = symbols.get(device.id, _STUDIO_SYMBOLS.get(device.KIND))
        if symbol is not None:
            catalogue.resolve(symbol)
        nodes.append(GraphNode(device.id, device.label, ports, symbol, reference=f'{studio.id}/{device.id}'))
    routes = tuple(studio.routing)
    route_keys = {(c.source.device, c.source.port, c.target.device, c.target.port) for c in routes}
    if set(connection_styles) - route_keys:
        raise ValueError('Studio style overrides reference unknown routes')
    edges = []
    for route in routes:
        key = (route.source.device, route.source.port, route.target.device, route.target.port)
        target = next(d for d in devices if d.id == route.target.device)
        arrival = next((arrival for arrival in getattr(target, 'arrivals', ())
                        if arrival.id == route.target.port and arrival.source == route.source), None)
        acoustic = arrival is not None
        style = connection_styles.get(key, ConnectionStyle.ACOUSTIC if acoustic else ConnectionStyle.ELECTRICAL)
        distance = getattr(getattr(arrival, 'distance_m', None), 'text', '') if acoustic and acoustic_labels else ''
        edges.append(GraphEdge(*key, label=f'{distance} m' if distance else '', style=style))
    master = getattr(studio, 'master', None)
    if master is not None:
        ports = (master.port,) + ((studio.master_right.port,) if getattr(studio, 'master_right', None) is not None else ())
        nodes.append(GraphNode('@master', 'Master output',
                               tuple(GraphPort(port, 'in', port, 'audio') for port in ports),
                               'output-master', reference=f'{studio.id}/master'))
        edges.extend(GraphEdge(master.device, port, '@master', port, style=ConnectionStyle.BUS)
                     for port in ports)
    return DirectedGraph(tuple(nodes), tuple(edges), f'Studio / {studio.id}')
