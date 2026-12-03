"""Shared fitted/rotated glyph geometry; both renderers consume the same transform."""
import math
from fontTools.pens.transformPen import TransformPen

def draw_text(run, node, pen):
    factor=min(1,node.max_width/run.width) if node.max_width is not None and run.width else 1
    angle=math.radians(node.angle);c=math.cos(angle);s=math.sin(angle)
    transform=(c*factor,s*factor,-s,c,node.x,node.y)
    run.draw(TransformPen(pen,transform),-run.width*{'start':0,'middle':.5,'end':1}[node.anchor],0)
