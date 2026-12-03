"""Reproduce the bounded 60-node/120-edge SVG qualification (not a benchmark SLA).

Run from the checkout with its environment activated:
    python scripts/qualify_graph_layout.py
The JSON report is generated under build/adoption-review/.
"""
import json
from pathlib import Path
import platform
import resource
import sys
import time
from unchartable import DiagramNode, DiagramEdge, TypedDiagram, Figure, render


def main():
    nodes=tuple(DiagramNode(str(i),f'N{i}') for i in range(60))
    edges=tuple(DiagramEdge(str(i),str((i+d)%60)) for i in range(60) for d in (1,7))
    model=TypedDiagram(nodes,edges,layout='network',show_relation_labels=False)
    started=time.perf_counter()
    result=render(Figure(model,4000,4000))
    elapsed=time.perf_counter()-started
    rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    report=dict(nodes=60,edges=120,canvas=[4000,4000],algorithm='network',seed=0,iterations=80,
                seconds=elapsed,svg_bytes=len(result.data),peak_process_rss_bytes=rss*(1 if sys.platform=='darwin' else 1024),
                python=platform.python_version(),platform=platform.platform())
    output=Path(__file__).resolve().parents[1]/'build/adoption-review'
    output.mkdir(parents=True,exist_ok=True)
    (output/'network-cost.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
