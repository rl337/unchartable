import io
import unittest
from dataclasses import replace
from pyiv import get_injector
from PIL import Image
from unchartable import *
from unchartable.scene import Group, Polyline


class ScientificTests(unittest.TestCase):
    def test_panels_align_plot_rectangles(self):
        first = Chart(('A','B'),(Series('Small',(1,2)),),kind='line',x_values=(0,1))
        second = Chart(('C','D'),(Series('Much longer legend',(10000,20000)),),kind='line',x_values=(0,10))
        service = get_injector(ChartConfig).inject(FigureService)
        scene = service.layout(Figure(PanelChart((first,second)),1200,1000))
        panels = scene.items[0].children
        axes = [next(n for n in panel.children if isinstance(n,Polyline) and len(n.points)==3) for panel in panels]
        self.assertEqual(axes[0].points,axes[1].points)
        # Shared X means the first trace occupies only a tenth of the shared width.
        traces = []
        for panel in panels:
            data = next(n for n in panel.children if isinstance(n,Group))
            traces.append(next(n for n in data.children if isinstance(n,Polyline) and n.role=='series'))
        self.assertAlmostEqual((traces[1].points[-1][0]-traces[1].points[0][0])/(traces[0].points[-1][0]-traces[0].points[0][0]),10)

    def test_scientific_components_both_backends(self):
        heat = Heatmap(('A','B'),('Low','High'),((0,1),(2,None)),show_values=True)
        radial = (PieChart(('A','B'),(1,3)), DoughnutChart(('A','B'),(1,3)), RingChart(('A','B'),(Series('Now',(1,3)),Series('Before',(3,1)))))
        for component in (heat, density((0,0,1),(0,0,1),bins=(2,2)), *radial):
            for config in (ChartConfig,PillowChartConfig):
                with self.subTest(component=type(component),config=config):
                    result = get_injector(config).inject(FigureService).render(Figure(component,800,600))
                    if result.media_type=='image/png':
                        im=Image.open(io.BytesIO(result.data)); self.assertEqual(im.size,(800,600))
                        self.assertGreater(len(im.getcolors(1000000)),3)
                    else: self.assertIn(b'<path',result.data)

    def test_density_counts_and_waveform_peaks(self):
        heat = density((0,0,1),(0,0,1),bins=(2,2))
        self.assertEqual(sum(sum(row) for row in heat.values),3)
        self.assertEqual(heat.values,((0,1),(2,0)))
        samples=[0]*2000; samples[121]=1; samples[122]=-1
        chart=waveform(samples,48000,max_points=100)
        self.assertIn(1,chart.series[0].values); self.assertIn(-1,chart.series[0].values)
        self.assertLessEqual(len(chart.categories),100)
        self.assertTrue(create_chart_service().render(spectrum((20,200,2000),(1,.5,.1))).data)

    def test_invalid_matrix_and_radial_values(self):
        for make in (lambda: Heatmap(('A',),('B',),((1,2),)), lambda: Heatmap(('A',),('B',),((None,),)),
                     lambda: PieChart(('A','B'),(-1,2)), lambda: PieChart(('A',),(0,))):
            with self.subTest(make=make), self.assertRaises(ValueError): make()

    def test_shared_y_and_incompatible_units(self):
        a=Chart(('A','B'),(Series('S',(1,2)),),kind='line')
        b=replace(a,series=(Series('S',(10,20)),))
        service=get_injector(ChartConfig).inject(FigureService)
        scene=service.layout(Figure(PanelChart((a,b),share_y=True),1200,1000))
        from unchartable.scene import Text
        labels=[[n.text for n in panel.children if isinstance(n,Text) and n.anchor=='end'] for panel in scene.items[0].children]
        self.assertEqual(labels[0],labels[1])
        share=replace(a,kind='area',bar_mode='share')
        with self.assertRaises(ValueError):
            service.layout(Figure(PanelChart((a,share),share_y=True),1200,1000))

    def test_doughnut_hole_in_independent_svg_raster(self):
        import resvg_py
        component=DoughnutChart(('A','B'),(1,3))
        for config in (ChartConfig,PillowChartConfig):
            result=get_injector(config).inject(FigureService).render(Figure(component,800,600))
            data=resvg_py.svg_to_bytes(svg_string=result.data.decode(),skip_system_fonts=True) if result.media_type=='image/svg+xml' else result.data
            image=Image.open(io.BytesIO(data)).convert('RGB')
            self.assertEqual(image.getpixel((330,318)),(255,255,255))
            self.assertNotEqual(image.getpixel((330,150)),(255,255,255))
