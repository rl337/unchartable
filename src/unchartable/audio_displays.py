"""Static audio observations presented with shared scene primitives."""
from dataclasses import dataclass
import math
from .chart_model import finite_number
from .components import label
from .scene import Rectangle, Text, Polyline


@dataclass(frozen=True)
class LevelMeter:
    values: tuple[float, ...]
    labels: tuple[str, ...] = ()
    minimum_db: float = -60
    maximum_db: float = 0
    peaks: tuple[float, ...] | None = None

    def __post_init__(self):
        object.__setattr__(self, 'values', tuple(self.values))
        object.__setattr__(self, 'labels', tuple(self.labels) or tuple(str(i+1) for i in range(len(self.values))))
        if self.peaks is not None: object.__setattr__(self, 'peaks', tuple(self.peaks))
        if not self.values or len(self.values)>32 or len(self.labels)!=len(self.values) or (self.peaks is not None and len(self.peaks)!=len(self.values)):
            raise ValueError('Meter needs 1–32 channels with matching labels and peaks')
        for text in self.labels: label(text)
        for value in (self.minimum_db, self.maximum_db, *self.values, *(self.peaks or ())): finite_number(value)
        if self.minimum_db>=self.maximum_db: raise ValueError('Meter dB range must increase')

    def arrange(self, context, width, height):
        skin=context.skin.chart_skin()
        left=60; right=width-16; top=28; bottom=height-40
        slot=(right-left)/len(self.values)
        if slot<24 or bottom-top<40 or any(context.renderer.measure_text(t,12)>slot-4 for t in self.labels):
            raise ValueError('Meter needs a larger viewport or shorter labels')
        items=[Rectangle(0,0,width,height,skin.background),Text(12,8,'Level (dBFS)',skin.text,14)]
        fraction=lambda db:max(0,min(1,(db-self.minimum_db)/(self.maximum_db-self.minimum_db)))
        for tick in (self.minimum_db,(self.minimum_db+self.maximum_db)/2,self.maximum_db):
            y=bottom-fraction(tick)*(bottom-top)
            items.extend((Polyline(((left,y),(right,y)),skin.grid,1),Text(left-7,y-6,f'{tick:g}',skin.text,12,'end')))
        for i,(value,name) in enumerate(zip(self.values,self.labels)):
            x=left+(i+.2)*slot;bar=slot*.6
            y=bottom-fraction(value)*(bottom-top)
            items.extend((Rectangle(x,top,bar,bottom-top,skin.grid),Rectangle(x,y,bar,bottom-y,skin.colors[i%len(skin.colors)]),Text(x+bar/2,bottom+10,name,skin.text,12,'middle')))
            if self.peaks is not None:
                peak=bottom-fraction(self.peaks[i])*(bottom-top)
                items.append(Polyline(((x,peak),(x+bar,peak)),skin.text,2))
        return tuple(items)


def dbfs(amplitude, floor=-60):
    """Convert a caller-supplied linear magnitude to dBFS for meter display."""
    finite_number(amplitude);finite_number(floor)
    if amplitude<0 or floor>=0: raise ValueError('Magnitude must be nonnegative and floor negative')
    return max(floor,20*math.log10(amplitude)) if amplitude else floor
