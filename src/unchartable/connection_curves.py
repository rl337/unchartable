"""Rounded quadratic Bézier routes with shared arc-length sampling."""
import math


def mix(a,b,t):return tuple(x+(y-x)*t for x,y in zip(a,b))


class BezierRoute:
    def __init__(self,points,radius=18):
        points=tuple(p for i,p in enumerate(points) if i==0 or p!=points[i-1])
        if len(points)<2:raise ValueError('Connection needs a nonzero route')
        self.pieces=[];current=points[0]
        for a,b,c in zip(points,points[1:],points[2:]):
            r=min(radius,math.dist(a,b)/2,math.dist(b,c)/2)
            entry=mix(b,a,r/math.dist(a,b));leave=mix(b,c,r/math.dist(b,c))
            self.pieces.append((current,entry));self.pieces.append((entry,b,leave));current=leave
        self.pieces.append((current,points[-1]))
        self.samples=[points[0]];self.table=[];distance=0
        for i,piece in enumerate(self.pieces):
            n=32 if len(piece)==3 else 1
            previous=piece[0]
            for step in range(1,n+1):
                t=step/n;point=self.evaluate(piece,t)
                length=math.dist(previous,point)
                self.table.append((distance,distance+length,i,(step-1)/n,t))
                distance+=length;self.samples.append(point);previous=point
        self.length=distance

    @staticmethod
    def evaluate(piece,t):
        if len(piece)==2:return mix(*piece,t)
        a,b,c=piece
        return mix(mix(a,b,t),mix(b,c,t),t)

    @staticmethod
    def commands(pieces):
        result=[('M',*pieces[0][0])]
        for piece in pieces:
            result.append(('L',*piece[-1]) if len(piece)==2 else ('Q',*piece[1],*piece[2]))
        return tuple(result)

    def split(self,fraction):
        target=self.length*fraction
        for start,end,i,t0,t1 in self.table:
            if target<=end and end>start:
                t=t0+(t1-t0)*(target-start)/(end-start);piece=self.pieces[i]
                point=self.evaluate(piece,t)
                if len(piece)==2:left=(piece[0],point);right=(point,piece[-1])
                else:
                    left=(piece[0],mix(piece[0],piece[1],t),point)
                    right=(point,mix(piece[1],piece[2],t),piece[-1])
                return self.commands([*self.pieces[:i],left]),self.commands([right,*self.pieces[i+1:]])
        return self.commands(self.pieces),(('M',*self.samples[-1]),('L',*self.samples[-1]))
