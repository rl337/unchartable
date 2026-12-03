Resolved mobile screen snapshots
================================

An authored mobile-style screen shown before and after a supplied state change. No mobile OS or event engine is simulated.

Install Python 3.11 or later and the current source:

    python -m pip install "git+https://github.com/rl337/unchartable.git"

Copy and run
------------

>>> from unchartable import create_render_session, Scene, Group, Rectangle, Text

>>> nodes = [dict(id='surface',type='rect',width=360,height=560,fill='#edf0f7',radius=24),dict(id='clock',type='text',x=24,y=34,text='9:41',font='ui',font_size=16,color='#253048'),dict(id='heading',type='text',x=24,y=90,text='Messages',font='ui',font_size=28,color='#253048'),dict(id='card',type='rect',x=20,y=130,width=320,height=110,fill='#ffffff',radius=14),dict(id='message',type='text',x=40,y=175,text='Report ready to review.',font='ui',font_size=18,color='#253048'),dict(id='status',type='text',x=40,y=210,text='Unread',font='ui',font_size=14,color='#4459b8'),dict(id='reply',type='rect',x=20,y=430,width=320,height=64,fill='#ffffff',radius=12),dict(id='reply-text',type='text',x=38,y=468,text='Type a reply',font='ui',font_size=18,color='#68717a'),dict(id='caret',type='caret',x=175,y=445,height=24,visible=False)]

>>> document = dict(canvas=dict(width=360,height=560),nodes=nodes)

>>> session = create_render_session()

>>> before = session.snapshots.layout(document)

>>> after = session.snapshots.layout(document,state={'status':{'text':'Read'},'reply-text':{'text':'Looks good'},'caret':{'visible':True}})

>>> figure = Scene(820,650,(Rectangle(0,0,820,650,'#ffffff'),Text(30,20,'Base screen','#253048',size=20),Text(430,20,'Supplied snapshot','#253048',size=20),Group(before.items,30,65),Group(after.items,430,65)))

>>> from pathlib import Path

>>> from unchartable import render

>>> image = render(figure)

>>> Path("build/examples").mkdir(parents=True, exist_ok=True)

>>> _ = Path("build/examples/resolved-mobile-snapshots.svg").write_bytes(image.data)
>>> import xml.etree.ElementTree as ET
>>> ET.fromstring(image.data).tag.endswith('svg')
True

API: ResolvedSceneService

Sizing and formats
------------------

The example uses explicit dimensions. For PNG install the pillow extra and
pass config=PillowChartConfig (or subclass it for custom styling) to render.

Common errors
-------------

Enlarge the viewport when labels or child content do not fit. Inputs must be
finite, dimensions positive, and missing values explicitly represented by None.
Resolved screens describe appearance only; application events remain external.
