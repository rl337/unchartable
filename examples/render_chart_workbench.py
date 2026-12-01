"""Runnable examples for the first four roadmap areas. Outputs SVG and PNG."""
from dataclasses import replace
from datetime import date
from io import BytesIO
from pathlib import Path as FilePath
import math
from PIL import Image as PILImage
from pyiv import get_injector
from unchartable import (
    Chart, Series, ChartView, ChartConfig, PillowChartConfig, Figure, FigureService,
    Axis, Scale, Annotation, PanelChart, Heatmap, ColorScale, waveform, spectrum,
    density, PieChart, DoughnutChart, RingChart, Grid, MeasuredColumn, Sized,
    RichText, Span, ImageView, PathView, Path,
)


def examples():
    labels=('Jan','Feb','Mar','Apr')
    mixed=Chart(labels,(Series('Actual',(12,18,16,25)),Series('Target',(15,17,20,24),kind='line')),
                title='Bars + line on one scale',y_label='Units',annotations=(Annotation(2,16,'Below target'),))
    area=Chart(labels,(Series('Direct',(12,20,16,25)),Series('Referral',(8,5,14,15))),kind='area',bar_mode='share',title='Share of acquisition',y_label='Share')
    log=spectrum((20,50,100,200,500,1000,2000,5000,10000),(1,3,8,5,2,1,.4,.2,.1),title='Spectrum / logarithmic frequency')
    dated=Chart(labels,(Series('Visits',(12,20,18,28)),),kind='line',
                x_values=(date(2026,1,1),date(2026,2,1),date(2026,3,1),date(2026,4,1)),
                x_axis=Axis(Scale('date'),ticks=(date(2026,1,1),date(2026,2,1),date(2026,4,1)),format='%b %d'),title='Calendar dates / fixed Y domain',
                y_axis=Axis(Scale(domain=(0,40))))
    heat=Heatmap(('Low','Mid','High'),('Violin','Cello','Drums'),((.8,.6,.2),(.9,.3,.1),(.4,.8,.9)),title='Band energy',show_values=True)
    ring=RingChart(('Search','Direct','Referral'),(Series('Now',(45,35,20)),Series('Before',(30,50,20))),title='Acquisition / dataset rings')
    yield 'workbench',Figure(Grid((ChartView(mixed),ChartView(area),ChartView(log),ChartView(dated),heat,ring),2,24),1600,1500,'#e9edf5',24)
    xs=tuple(i/100 for i in range(101))
    samples=tuple(math.sin(i*.18)*math.exp(-i/900) for i in range(4000))
    signal=replace(waveform(samples,4000,title='Waveform / peaks preserved'),y_axis=Axis(Scale(domain=(-1,1))))
    envelope=Chart(tuple(str(i) for i in range(len(xs))),(Series('Envelope',tuple(math.exp(-x*5) for x in xs)),),kind='line',x_values=xs,title='Decay envelope / same time axis',y_label='Amplitude')
    yield 'panels',Figure(PanelChart((signal,envelope)),1200,1000,'#e9edf5',20)
    bubbles=Chart(('A','B','C','D'),(Series('Observations',(3,7,4,8),sizes=(60,400,200,700)),),kind='scatter',x_values=(1,2,4,8),title='Bubble area encodes size')
    count=density(tuple(math.sin(i*.7)+math.sin(i*.13) for i in range(500)),tuple(math.cos(i*.33) for i in range(500)),bins=(6,5))
    yield 'coverage',Figure(Grid((PieChart(('A','B','C'),(2,3,5),title='Pie'),DoughnutChart(('A','B','C'),(2,3,5),title='Doughnut'),ChartView(bubbles),count),2,24),1400,1000,'#e9edf5',20)
    # A small image produced locally for the embedded-image example.
    image=PILImage.new('RGB',(240,100),'#dce8ff')
    stream=BytesIO();image.save(stream,format='PNG')
    curve=Path((('M',0,80),('C',25,0,75,100,100,20)),stroke='#3455aa',width=3)
    composition=MeasuredColumn((
        RichText((Span('A measured report\n',size=26),Span('Charts, prose, images and vector art share one figure. ',size=17),Span('No screenshots required.',color='#3455aa',size=17))),
        Sized(ChartView(mixed),360),
        Sized(Grid((ImageView(stream.getvalue()),PathView((curve,),100,100)),2),140),
        RichText((Span('Source: ',color='#667085'),Span('synthetic data',family='monospace'))),
    ))
    yield 'composition',Figure(composition,1000,760,'#ffffff',24)


def main():
    output=FilePath('build/workbench');output.mkdir(parents=True,exist_ok=True)
    for name,figure in examples():
        for config,extension in ((ChartConfig,'svg'),(PillowChartConfig,'png')):
            service=get_injector(config).inject(FigureService)
            (output/f'{name}.{extension}').write_bytes(service.render(figure).data)
            print(output/f'{name}.{extension}')


if __name__=='__main__':main()
