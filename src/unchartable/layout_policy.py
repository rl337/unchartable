"""Deterministic bounded placement policies, independent of edge semantics."""
import math
import random


def ranks(names,arcs):
    # SCC condensation via bounded reachability (at most 60 nodes). Nodes within
    # a feedback component share a rank; original arcs are never changed.
    reach={n:{n} for n in names}
    for a,b in arcs:reach[a].add(b)
    for pivot in names:
        for n in names:
            if pivot in reach[n]:reach[n].update(reach[pivot])
    groups=[];seen=set()
    for n in names:
        if n not in seen:
            group=tuple(v for v in names if v in reach[n] and n in reach[v]);groups.append(group);seen.update(group)
    owner={n:i for i,g in enumerate(groups) for n in g}
    pending=set(range(len(groups)));rank={}
    while pending:
        ready=[i for i in sorted(pending) if all(owner[a] in rank or owner[a]==i for a,b in arcs if owner[b]==i)]
        if not ready:raise ValueError('Invalid component graph')
        for i in ready:
            rank[i]=max((rank[owner[a]]+1 for a,b in arcs if owner[b]==i and owner[a]!=i),default=0);pending.remove(i)
    return {n:rank[owner[n]] for n in names}


def place(names,sizes,arcs,options,direction=None,algorithm=None):
    direction=direction or options.direction;algorithm=algorithm or options.algorithm
    if direction not in ('LR','RL','TB','BT') or algorithm not in ('hierarchy','network'):raise ValueError('Supported directions LR/RL/TB/BT; algorithms hierarchy/network')
    vertical=direction in ('TB','BT')
    dims={n:(sizes[n][1],sizes[n][0]) if vertical else sizes[n] for n in names}
    positions={}
    if algorithm=='hierarchy':
        rank=ranks(names,arcs);at=0
        for column in range(max(rank.values())+1):
            column_names=[n for n in names if rank[n]==column];y=0
            for n in column_names:positions[n]=(at,y);y+=dims[n][1]+options.row_gap+32
            at+=max(dims[n][0] for n in column_names)+options.column_gap
    else:
        rng=random.Random(options.seed)
        points={n:[rng.uniform(-1,1),rng.uniform(-1,1)] for n in names}
        for iteration in range(options.iterations):
            forces={n:[0.,0.] for n in names}
            for i,a in enumerate(names):
                for b in names[i+1:]:
                    dx,dy=points[a][0]-points[b][0],points[a][1]-points[b][1];distance=max(.01,math.hypot(dx,dy))
                    for k,v in enumerate((dx,dy)):
                        f=v/(distance*distance)*.08;forces[a][k]+=f;forces[b][k]-=f
            for a,b in arcs:
                for k in (0,1):
                    f=(points[b][k]-points[a][k])*.05;forces[a][k]+=f;forces[b][k]-=f
            temperature=.15*(1-iteration/options.iterations)
            for n in names:
                for k in (0,1):points[n][k]+=max(-temperature,min(temperature,forces[n][k]))
        # Quantize the force result to measured nonoverlapping cells. This keeps
        # the optimization bounded and never relies on an unbounded overlap repair.
        columns=max(1,math.ceil(math.sqrt(len(names))));cw=max(d[0] for d in dims.values())+options.column_gap;ch=max(d[1] for d in dims.values())+options.row_gap+32
        ordered=sorted(names,key=lambda n:(points[n][0],n))
        for column in range(columns):
            group=sorted(ordered[column*columns:(column+1)*columns],key=lambda n:(points[n][1],n))
            for row,n in enumerate(group):positions[n]=(column*cw,row*ch)
    total=max(positions[n][0]+dims[n][0] for n in names)
    if direction in ('RL','BT'):positions={n:(total-x-dims[n][0],y) for n,(x,y) in positions.items()}
    if vertical:positions={n:(y,x) for n,(x,y) in positions.items()}
    return positions


def contained(names,sizes,arcs,groups,options,direction=None,algorithm=None):
    """Place flat groups as measured supernodes, with matching local policies."""
    if not groups:return place(names,sizes,arcs,options,direction,algorithm)
    if len(groups)==1 and set(groups[0].nodes)==set(names):
        local=place(names,sizes,arcs,options,direction,algorithm)
        return {n:(x+24,y+44) for n,(x,y) in local.items()}
    blocks=[];owner={};local={};dims={}
    for group in groups:
        members=[n for n in names if n in group.nodes]
        if not members:continue
        key=('group',group.id);blocks.append(key)
        from dataclasses import replace
        internal_options=replace(options,column_gap=max(80,options.column_gap-48))
        internal=place(members,sizes,[(a,b) for a,b in arcs if a in members and b in members],internal_options,direction,algorithm)
        for n in members:owner[n]=key;local[n]=(24+internal[n][0],44+internal[n][1])
        dims[key]=(max(local[n][0]+sizes[n][0] for n in members)+24,max(local[n][1]+sizes[n][1] for n in members)+24)
    for n in names:
        if n not in owner:key=('node',n);blocks.append(key);owner[n]=key;local[n]=(0,0);dims[key]=sizes[n]
    outer=place(blocks,dims,list(dict.fromkeys((owner[a],owner[b]) for a,b in arcs if owner[a]!=owner[b])),options,direction,algorithm)
    return {n:(outer[owner[n]][0]+local[n][0],outer[owner[n]][1]+local[n][1]) for n in names}
