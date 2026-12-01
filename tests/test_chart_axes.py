from datetime import date
import unittest
from unchartable import *
from unchartable.scene import Circle, Group, Polyline, Text


def walk(nodes):
    for node in nodes:
        if isinstance(node, Group):
            yield from walk(node.children)
        else:
            yield node


class AxisTests(unittest.TestCase):
    def test_scale_positions(self):
        for scale, values, expected in (
            (Scale(domain=(0, 10)), (0, 5, 10), (0, .5, 1)),
            (Scale('log', (1, 100)), (1, 10, 100), (0, .5, 1)),
            (Scale(reverse=True), (0, 5, 10), (1, .5, 0)),
            (Scale('date'), (date(2026, 1, 1), date(2026, 1, 2), date(2026, 1, 3)), (0, .5, 1)),
        ):
            with self.subTest(scale=scale):
                bounds = scale.resolve(values)
                self.assertEqual(tuple(scale.fraction(v, bounds) for v in values), expected)

    def test_log_reverse_date_and_annotations_render(self):
        for config in (ChartConfig, PillowChartConfig):
            for axis, xs in ((Axis(Scale('log', reverse=True)), (1, 10, 100)),
                             (Axis(Scale('date'), ticks=(date(2026,1,1), date(2026,1,3))), (date(2026,1,1),date(2026,1,2),date(2026,1,3)))):
                with self.subTest(config=config, axis=axis):
                    chart = Chart(('A','B','C'), (Series('S',(1,10,100)),), kind='line', x_values=xs, x_axis=axis,
                                  y_axis=Axis(Scale('log')), annotations=(Annotation(xs[1],10,'Peak'),))
                    service = create_chart_service(config)
                    self.assertTrue(service.render(chart).data)
                    dots = [n for n in walk(service.layout(chart).items) if isinstance(n,Circle)]
                    self.assertAlmostEqual(abs(dots[1].y-dots[0].y), abs(dots[2].y-dots[1].y))

    def test_explicit_domains_clip(self):
        chart = Chart(('A','B'), (Series('S',(-100,100)),), kind='line', y_axis=Axis(Scale(domain=(-1,1))))
        scene = create_chart_service().layout(chart)
        group = next(n for n in scene.items if isinstance(n,Group))
        self.assertIsNotNone(group.clip)

    def test_invalid_scales(self):
        for make in (lambda: Scale('log',(0,10)), lambda: Scale(domain=(2,1)),
                     lambda: Scale('log').resolve((0,1)),
                     lambda: Chart(('A',),(Series('S',(1,)),),y_axis=Axis(Scale('log')))):
            with self.subTest(make=make), self.assertRaises(ValueError): make()

    def test_area_shares_and_mixed_layers(self):
        for config in (ChartConfig,PillowChartConfig):
            chart = Chart(('A','B'),(Series('One',(1,1)),Series('Two',(3,3))),kind='area',bar_mode='share')
            scene = create_chart_service(config).layout(chart)
            areas = [n for n in scene.items if isinstance(n,Polyline) and n.role=='series']
            self.assertEqual(len(areas),2)
            self.assertAlmostEqual(abs(areas[1].points[0][1]-areas[1].points[-1][1])/abs(areas[0].points[0][1]-areas[0].points[-1][1]),3)
            self.assertTrue(create_chart_service(config).render(chart).data)
            mixed = Chart(('A','B'),(Series('Bars',(1,3)),Series('Line',(2,4),kind=ChartKind.LINE)))
            self.assertTrue(create_chart_service(config).render(mixed).data)

    def test_bubble_area(self):
        chart = Chart(('A','B'),(Series('S',(1,2),sizes=(10,40)),),kind='scatter')
        dots = [n for n in create_chart_service().layout(chart).items if isinstance(n,Circle)]
        self.assertAlmostEqual(dots[1].radius/dots[0].radius,2)

    def test_reversed_categories_and_missing_mixed_line(self):
        chart = Chart(('A','B','C'), (Series('Bars',(1,2,3)),Series('Line',(2,None,4),kind='line')),
                      x_axis=Axis(Scale(reverse=True)))
        service=create_chart_service()
        nodes=service.layout(chart).items
        labels=[n for n in nodes if isinstance(n,Text) and n.text in chart.categories]
        self.assertEqual([n.text for n in sorted(labels,key=lambda n:n.x)],['C','B','A'])
        self.assertTrue(service.render(chart).data)

    def test_area_validation_and_annotation_wrapping(self):
        for values in ((1,None),(1,-1)):
            with self.subTest(values=values),self.assertRaises(ValueError):
                create_chart_service().render(Chart(('A','B'),(Series('S',values),),kind='area',bar_mode='stacked'))
        chart=Chart(('A','B'),(Series('S',(1,2)),),kind='line',annotations=(Annotation(0,1,'Several words need wrapping',max_width=80),))
        texts=[n for n in create_chart_service().layout(chart).items if isinstance(n,Text)]
        self.assertIn('wrapping',[n.text for n in texts])
