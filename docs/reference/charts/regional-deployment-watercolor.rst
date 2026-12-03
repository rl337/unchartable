Regional deployment / watercolor
================================

Paired dotted dividers and owner-coloured boundary labels surround measured deployment groups.

Install Python 3.11 or later and the current source:

    python -m pip install "git+https://github.com/rl337/unchartable.git"

Copy and run
------------

>>> from unchartable import *

>>> class ExampleConfig(ChartConfig):
...     def get_widget_skin(self):
...         return palette_skin('watercolor')

>>> nodes = tuple(DiagramNode(key,label,kind="process") for key,label in (('a_api', 'Application API'), ('a_worker', 'Job worker'), ('b_ingest', 'Data connector'), ('b_export', 'Document exporter'), ('db', 'Database'), ('filer', 'Internal filer'), ('s3', 'Amazon S3'), ('airtable', 'Airtable'), ('docs', 'Google Docs')))

>>> edges = tuple(DiagramEdge(a,b,"flow",label) for a,b,label in (('a_api', 'a_worker', 'jobs'), ('b_ingest', 'b_export', 'content'), ('a_api', 'db', 'query'), ('a_worker', 'filer', 'files'), ('a_worker', 's3', 'uploads'), ('b_ingest', 'airtable', 'records'), ('b_export', 'docs', 'documents')))

>>> groups = tuple(DiagramGroup(key,label,members) for key,label,members in (('helm_a', 'Helm chart A', ('a_api', 'a_worker')), ('helm_b', 'Helm chart B', ('b_ingest', 'b_export'))))

>>> regions = tuple(DiagramRegion(key,label,members) for key,label,members in (('kubernetes', 'Within Kubernetes', ('a_api', 'a_worker', 'b_ingest', 'b_export')), ('internal', 'Internal cluster / outside Kubernetes', ('db', 'filer')), ('external', 'External third-party services', ('s3', 'airtable', 'docs'))))

>>> model = TypedDiagram(nodes,edges,kind="flow",groups=groups,regions=regions,region_layout="radial",boundary_style="paired-dotted")

>>> figure = Figure(model,2400,1800)

>>> from pathlib import Path

>>> from unchartable import render

>>> image = render(figure, config=ExampleConfig)

>>> Path("build/examples").mkdir(parents=True, exist_ok=True)

>>> _ = Path("build/examples/regional-deployment-watercolor.svg").write_bytes(image.data)
>>> import xml.etree.ElementTree as ET
>>> ET.fromstring(image.data).tag.endswith('svg')
True

API: TypedDiagram

Sizing and formats
------------------

The example uses explicit dimensions. For PNG install the pillow extra and
pass config=PillowChartConfig (or subclass it for custom styling) to render.

Common errors
-------------

Enlarge the viewport when labels or child content do not fit. Inputs must be
finite, dimensions positive, and missing values explicitly represented by None.
Resolved screens describe appearance only; application events remain external.
