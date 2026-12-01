"""Node bodies own their measured bounds, port anchors, and vector appearance."""
from dataclasses import dataclass
import math
from .scene import Rectangle, Circle, Text, Skin


class NodeShape:
    """Default rectangular graph-node silhouette extension point.

    Parameters and behaviour
    ------------------------
    Construct with no arguments; assign an instance to GraphNode.shape.
    measure() returns bounds from label width, port width and count. anchor()
    places ports, geometry() draws the body, port_color() selects terminal ink,
    and symbol_origin() places the glyph. Overrides must keep these mutually
    consistent so routing has accurate bounds.

    Examples
    --------
    >>> from unchartable import NodeShape
    >>> NodeShape().measure(50, 20, 1)
    (190, 148)
    """
    def measure(self, label_width, port_width, port_count):
        return math.ceil(max(190,label_width+28,2*port_width+36)),126+port_count*22

    def anchor(self, width, height, direction, index, count):
        return (0 if direction=='in' else width),126+index*22

    def geometry(self, label, width, height, paint):
        return (Rectangle(0,0,width,height,paint.border,radius=8),
                Rectangle(paint.border_width,paint.border_width,width-2*paint.border_width,height-2*paint.border_width,paint.background,radius=max(0,8-paint.border_width)),
                Text(width/2,12,label,paint.foreground,16,'middle'))

    def port_color(self, paint):return paint.foreground

    def symbol_origin(self, width, height):return (width-64)/2,40


@dataclass(frozen=True)
class BombNodeShape(NodeShape):
    """Decorative spherical or rounded-box graph-node body.

    Parameters and behaviour
    ------------------------
    rounded_rectangle defaults to False (sphere). fill, highlight and text are
    six-digit hex colours. This only changes geometry; it does not add behaviour.
    Assign to GraphNode.shape. Node measurement grows for labels and ports;
    invalid colours or a nonboolean shape selector raise ValueError.

    Examples
    --------
    >>> from unchartable import BombNodeShape
    >>> BombNodeShape().rounded_rectangle
    False
    """
    rounded_rectangle: bool = False
    fill: str = '#252633'
    highlight: str = '#555666'
    text: str = '#fff4dc'

    def __post_init__(self):
        if type(self.rounded_rectangle) is not bool:
            raise ValueError('rounded_rectangle must be boolean')
        Skin(colors=(self.fill,self.highlight,self.text))

    def measure(self, label_width, port_width, port_count):
        width=math.ceil(max(210,(label_width+40)*1.2,(port_width*2+48)*1.2))
        height=max(190,110+port_count*44)
        return (width,height) if self.rounded_rectangle else (max(width,height),)*2

    def anchor(self, width, height, direction, index, count):
        y=height/2+(index-(count-1)/2)*22
        inset=0 if self.rounded_rectangle else width/2-math.sqrt(max(0,(width/2)**2-(y-height/2)**2))
        return (inset if direction=='in' else width-inset),y

    def geometry(self, label, width, height, paint):
        body=Rectangle(0,0,width,height,self.fill,radius=32) if self.rounded_rectangle else Circle(width/2,height/2,width/2,self.fill)
        return (body,Circle(width*.26,height*.18,9,self.highlight),
                Text(width/2,height*.28,label,self.text,16,'middle'))

    def port_color(self, paint):return self.text

    def symbol_origin(self, width, height):return (width-64)/2,height*.62
