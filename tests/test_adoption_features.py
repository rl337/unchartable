"""Native post-adoption contracts: supplied data, fitting, paints and metadata."""
from dataclasses import replace, FrozenInstanceError
from io import BytesIO
import json
from pathlib import Path
import unittest
from PIL import Image
from unchartable import *
from unchartable.components import LayoutContext
from unchartable.scene import Text, Rectangle, Circle, Polyline, Group
from unchartable.text_geometry import draw_text
from fontTools.pens.boundsPen import BoundsPen


def flatten(items):
    for item in items:
        yield item
        if isinstance(item,Group):yield from flatten(item.children)


def context(config=ChartConfig):
    service=create_figure_service(config)
    return LayoutContext(service.renderer,service.chart_layout,service.skin,service.graphs,service.composer)


class AdoptionFeatureTests(unittest.TestCase):
    def test_fitted_text_geometry_and_snapshots(self):
        ctx=context();layout=ctx.renderer.text_layout
        for value in ('','   ','Ag descender','e\u0301 long text'):
            for anchor in ('start','middle','end'):
                for weight,style in ((400,'normal'),(700,'italic')):
                    run=layout.shape(value,24,weight=weight,style=style)
                    original=Text(100,20,value,'#223344',24,anchor,weight=weight,style=style)
                    fitted=replace(original,max_width=40)
                    a,b=BoundsPen(None),BoundsPen(None)
                    draw_text(run,original,a);draw_text(run,fitted,b)
                    if a.bounds:
                        self.assertAlmostEqual(a.bounds[1],b.bounds[1]);self.assertAlmostEqual(a.bounds[3],b.bounds[3])
                        ratio=min(1,40/run.width)
                        self.assertAlmostEqual(b.bounds[2]-b.bounds[0],(a.bounds[2]-a.bounds[0])*ratio)
                    for cfg in (ChartConfig,PillowChartConfig):self.assertTrue(render(Scene(240,80,(fitted,)),config=cfg).data)
        session=create_render_session()
        doc={'canvas':{'width':240,'height':120},'nodes':[{'id':'t','type':'text','text':'A long line\nshort','max_width':50,'font_size':24}]}
        base=session.snapshot(doc)
        session.snapshot(doc,state={'t':{'max_width':100}})
        self.assertEqual(base.data,session.snapshot(doc).data)
        for bad in (0,-1,float('nan'),float('inf'),True):
            with self.assertRaises(ValueError):Text(0,0,'A','#000000',max_width=bad)
        with self.assertRaises(ValueError):session.snapshot(doc,state={'t':{'wrap_width':40}})

    def test_rgba_display_and_background(self):
        ctx=context();display=SevenSegmentDisplay('1',suffix='PM',lit='#00ff0080',unlit='#00000000',hide_inactive=True)
        items=display.arrange(ctx,160,100)
        self.assertEqual(len([x for x in items if isinstance(x,Rectangle)]),2)
        self.assertTrue(all(x.fill=='#00ff0080' for x in items))
        self.assertGreater(len(SevenSegmentDisplay('1').arrange(ctx,160,100)),len(items))
        for background in ('#000000','#ffffff','#12345680'):
            fig=Figure(display,200,140,background=background)
            session=create_render_session(PillowChartConfig)
            raw=session.render_rgba(fig);encoded=Image.open(BytesIO(session.render(fig).data)).convert('RGBA')
            self.assertEqual(raw.tobytes(),encoded.tobytes())
            self.assertTrue(render(fig).data)
        with self.assertRaises(ValueError):SevenSegmentDisplay('1',hide_inactive='yes')

    def test_compact_positions_extrema_gaps_and_small_meter(self):
        ctx=context()
        model=CompactWaveform((0,1,4,6),(-1,None,-.5),(.5,None,1))
        bins=[r for r in model.arrange(ctx,600,140) if isinstance(r,Rectangle)]
        self.assertEqual(len(bins),2)
        self.assertAlmostEqual(bins[1].width/bins[0].width,2)
        self.assertGreater(bins[0].height,0)
        spectrum=CompactSpectrum((10,30,100),(1,None,2),(10,100),(0,2))
        items=spectrum.arrange(ctx,400,140)
        self.assertEqual(sum(isinstance(x,Circle) for x in items),2)
        self.assertFalse(any(isinstance(x,Polyline) for x in items))
        meter=CompactMeter((-18,None),peaks=(-6,None))
        self.assertEqual(sum(getattr(x,'role','')=='meter-lit' for x in meter.arrange(ctx,48,80)),8)
        for cfg in (ChartConfig,PillowChartConfig):
            for component in (model,spectrum):self.assertTrue(render(Figure(component,400,140,padding=0),config=cfg).data)
            self.assertTrue(render(Figure(Row((meter,meter),gap=0),96,80,padding=0),config=cfg).data)
        with self.assertRaises(ValueError):CompactWaveform((0,1),(None,),(1,))
        with self.assertRaises(ValueError):CompactSpectrum((1,2),(1,2),(1,2),(0,1))

    def test_symlog_scales_and_shared_bounds(self):
        scale=ColorScale(domain=(-100,100),midpoint=0,transform='symlog',linear_threshold=1,low='#0000ff',high='#ff0000')
        self.assertEqual(scale.color(0,scale.domain),'#ffffff')
        for v in (0,.5,1,10,100):
            self.assertAlmostEqual(scale.fraction(v,scale.domain)+scale.fraction(-v,scale.domain),1)
            self.assertAlmostEqual(scale.value_at(scale.fraction(v,scale.domain),scale.domain),v)
        self.assertEqual(scale.color(1000,scale.domain),'#ff0000')
        self.assertEqual(scale.color(None,scale.domain),scale.missing)
        self.assertAlmostEqual(scale.mapped(1-1e-9),scale.mapped(1+1e-9),places=7)
        for cfg in (ChartConfig,PillowChartConfig):
            self.assertTrue(render(Heatmap(('A','B','C'),('row',),((-100,None,100),),colors=scale),config=cfg).data)
        with self.assertRaises(ValueError):ColorScale(transform='symlog',linear_threshold=0)
        with self.assertRaises(ValueError):replace(scale,midpoint=100).color(0,(-100,100))

    def test_dense_labels_and_bar_colour_data(self):
        names=tuple(f'Band {i} frequency' for i in range(11))
        values=tuple(None if i==3 else i+1 for i in range(11))
        colors=tuple('#e76f51' if i==5 else None for i in range(11))
        series=Series('Energy',values,colors=colors,color_labels=tuple('Selected' for _ in names))
        model=Chart(names,(series,),x_axis=Axis(label_wrap=75,label_angle=60),width=1200,height=700)
        scene=create_chart_service().layout(model)
        bars=[x for x in flatten(scene.items) if getattr(x,'role','')=='bar']
        self.assertEqual(len(bars),10);self.assertEqual(sum(x.fill=='#e76f51' for x in bars),1)
        self.assertEqual(model.series[0].values,values)
        for cfg in (ChartConfig,PillowChartConfig):self.assertTrue(render(model,config=cfg).data)
        for mode in ('stacked','share'):
            complete=replace(model,series=(replace(series,values=tuple(range(1,12))),),bar_mode=mode)
            self.assertTrue(render(complete).data)
        with self.assertRaises(ValueError):Series('Bad',(1,2),colors=('#ff0000',))

    def test_symbol_metadata_and_identity(self):
        symbols=SchematicSymbols();identity=symbols.content_identity
        self.assertEqual(len(symbols.ids),53)
        for key in symbols.ids:
            record=symbols.metadata(key)
            self.assertEqual(record.canonical_id,key)
            self.assertTrue(symbols.geometry(key))
            for alias in record.aliases:self.assertEqual(symbols.metadata(alias),record)
            self.assertEqual(record.anchors,(('left',0,.5),('right',1,.5),('top',.5,0),('bottom',.5,1)))
        with self.assertRaises(FrozenInstanceError):symbols.metadata('violin').family='changed'
        self.assertEqual(identity,SchematicSymbols().content_identity)
        symbols._catalogue['symbols'][0]['label']='Changed'
        self.assertNotEqual(identity,symbols.content_identity)

    def test_compact_axis_ink_stays_inside_viewport(self):
        ctx=context()
        for model in (CompactWaveform((0,1),(0,),(1000000,),domain=(0,1000000),axes=True),CompactSpectrum((0,1),(0,1),(0,1),axes=True),CompactMeter((-18,-9),axes=True)):
            for item in model.arrange(ctx,400,140):
                if isinstance(item,Text):
                    pen=BoundsPen(None);draw_text(ctx.renderer.text_layout.shape(item.text,item.size),item,pen)
                    if pen.bounds:
                        l,t,r,b=pen.bounds
                        self.assertGreaterEqual(l,0);self.assertGreaterEqual(t,0)
                        self.assertLessEqual(r,400);self.assertLessEqual(b,140)

    def test_catalogue_metadata_against_retained_fixture(self):
        from pathlib import Path as FilePath
        data=json.loads(FilePath('tests/fixtures/consumers/symbol-metadata.json').read_text())
        symbols=SchematicSymbols()
        self.assertEqual(symbols.ids,tuple(r['id'] for r in data['symbols']))
        for record in data['symbols']:
            got=symbols.metadata(record['id'])
            self.assertEqual((got.label,got.family,got.parent),(record['label'],record['family'],record['parent']))
            self.assertEqual(set(got.aliases),{a for a,target in data['aliases'].items() if target==got.canonical_id})

    def test_new_component_skin_matrix_both_backends(self):
        import sys
        sys.path.insert(0,'examples')
        from site_gallery import examples
        for entry in examples():
            if entry.slug.startswith(('compact-waveform-','compact-spectrum-','compact-meter-','signed-scale-','dense-labels-','translucent-readout-')):
                for base in (ChartConfig,PillowChartConfig):
                    class Config(base):
                        def get_widget_skin(self):return entry.skin
                    with self.subTest(slug=entry.slug,backend=base):self.assertTrue(render(entry.figure,config=Config).data)

    def test_dense_labels_use_custom_font_ink(self):
        class Mono(FontProvider):
            def path(self,family='sans-serif'):return super().path('monospace')
        for base in (ChartConfig,PillowChartConfig):
            class Config(base):
                def get_font_provider_class(self):return Mono
            service=create_chart_service(Config)
            for angle in (-60,60,90):
                chart=Chart(tuple(f'Band {i} frequency' for i in range(11)),(Series('Energy',tuple(range(11))),),x_axis=Axis(label_wrap=90,label_angle=angle),width=1400,height=700)
                scene=service.layout(chart)
                labels=[g for g in scene.items if isinstance(g,Group) and g.children and all(isinstance(t,Text) for t in g.children)]
                self.assertEqual(len(labels),11)
                boxes=[]
                for group in labels:
                    bounds=[]
                    for item in group.children:
                        pen=BoundsPen(None);draw_text(service.renderer.text_layout.shape(item.text,item.size),item,pen)
                        l,t,r,b=pen.bounds;bounds.append((l+group.x,t+group.y,r+group.x,b+group.y))
                    box=(min(x[0] for x in bounds),min(x[1] for x in bounds),max(x[2] for x in bounds),max(x[3] for x in bounds))
                    self.assertGreaterEqual(box[0],0);self.assertLessEqual(box[2],1400);self.assertLessEqual(box[3],700)
                    if boxes:self.assertGreater(box[0],boxes[-1][2])
                    boxes.append(box)
                self.assertTrue(render(chart,config=Config).data)

    def test_panel_scale_native_adapter_and_colour_key_agree(self):
        scale=PanelScale('signed',(-100,100),'dB',('#0000ff','#ffffff','#ff0000'),'diverging',0,'symlog',10)
        panel=ScientificPanel('p','Signed','dB','Band',(PanelSeries('a','A',(-10,None,10)),),kind='heatmap',scale='signed')
        model=ScientificPanels((0,1,2,3),(.5,1.5,2.5),(panel,),'Time','Missing',scales=(scale,))
        document={**model.document,'format':'studio.panels','version':1}
        native=socials_panels(document).to_native()
        self.assertEqual(native.scales[0],scale)
        self.assertEqual(render(Figure(model,1000,700)).data,render(Figure(native,1000,700)).data)
        items=model.arrange(context(),1000,700)
        cells=[i for i in items if getattr(i,'role','')=='panel-heatmap-cell']
        policy=ColorScale(low='#0000ff',high='#ff0000',midpoint=0,transform='symlog',linear_threshold=10)
        self.assertEqual([i.fill for i in cells],[policy.color(v,(-100,100)) for v in (-10,10)])
        self.assertTrue(any(isinstance(i,Text) and i.text=='0' for i in items))
        self.assertTrue(render(Figure(model,1000,700),config=PillowChartConfig).data)

    def test_label_bounds_include_overhang_and_combining_marks(self):
        from unchartable.label_layout import label_extent,label_items
        from unchartable.renderers.pillow_renderer import PillowOptions
        # Portable custom regular-face fixture with italic glyph overhangs.
        import tempfile
        from fontTools.ttLib import TTFont
        folder=tempfile.TemporaryDirectory();self.addCleanup(folder.cleanup)
        path=folder.name+'/overhang.ttf'
        font=TTFont(FontProvider().resolve('sans-serif',style='italic'))
        font['head'].macStyle &= ~2
        font['OS/2'].fsSelection &= ~1
        font['post'].italicAngle=0
        font.save(path);font.close()
        class SuppliedFont(PillowChartConfig):
            def get_pillow_options(self):return PillowOptions(font_path=path)
        for config in (ChartConfig,SuppliedFont):
            renderer=context(config).renderer
            for lines in (('fff',),('A'+'\u0301'*6,'A'+'\u0301'*6)):
                for angle in (0,60,90,-90):
                    w,h=label_extent(renderer,lines,angle)
                    measured=[]
                    for item in label_items(lines,angle,'#000000',renderer):
                        run=renderer.text_layout.shape(item.text,14,font_path=getattr(getattr(renderer,'options',None),'font_path',None))
                        pen=BoundsPen(None);draw_text(run,item,pen)
                        l,t,r,b=pen.bounds
                        self.assertGreaterEqual(l,-w/2-1e-8);self.assertLessEqual(r,w/2+1e-8)
                        self.assertGreaterEqual(t,-1e-8);self.assertLessEqual(b,h+1e-8)
                        measured.append((l,t,r,b))
                    if len(measured)>1:
                        a,b=measured
                        if angle==0:self.assertGreaterEqual(b[1]-a[3],4-1e-8)
                        if angle==90:self.assertGreaterEqual(a[0]-b[2],4-1e-8)
                        if angle==-90:self.assertGreaterEqual(b[0]-a[2],4-1e-8)
