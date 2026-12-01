"""Deterministic Manhattan routing around measured node obstacles."""
import heapq


def clear_segment(a,b,obstacles):
    x1,y1=a;x2,y2=b
    if x1!=x2 and y1!=y2:return False
    for x,y,w,h in obstacles:
        if x1==x2 and x<x1<x+w and max(min(y1,y2),y)<min(max(y1,y2),y+h):return False
        if y1==y2 and y<y1<y+h and max(min(x1,x2),x)<min(max(x1,x2),x+w):return False
    return True


def route(start,end,obstacles,width,height,used=()):
    xs=sorted({start[0],end[0],8,width-8,*(v for x,y,w,h in obstacles for v in (x-1,x+w+1) if 0<=v<=width)})
    ys=sorted({start[1],end[1],8,height-8,*(v for x,y,w,h in obstacles for v in (y-1,y+h+1) if 0<=v<=height)})
    origin=(xs.index(start[0]),ys.index(start[1]),'')
    goal=(xs.index(end[0]),ys.index(end[1]))
    queue=[(0,0,origin)];cost={origin:0};previous={}
    while queue:
        _,distance,state=heapq.heappop(queue)
        if distance!=cost.get(state):continue
        i,j,direction=state
        if (i,j)==goal:
            points=[]
            while state in previous:
                points.append((xs[state[0]],ys[state[1]]));state=previous[state]
            points.append(start);points.reverse()
            compact=[]
            for point in points:
                if len(compact)>1 and (compact[-2][0]==compact[-1][0]==point[0] or compact[-2][1]==compact[-1][1]==point[1]):compact.pop()
                compact.append(point)
            return tuple(compact)
        a=(xs[i],ys[j])
        for ni,nj,nd in ((i-1,j,'h'),(i+1,j,'h'),(i,j-1,'v'),(i,j+1,'v')):
            if not (0<=ni<len(xs) and 0<=nj<len(ys)):continue
            b=(xs[ni],ys[nj])
            if not clear_segment(a,b,obstacles):continue
            overlap=0
            for c,d in used:
                if a[0]==b[0]==c[0]==d[0] and max(min(a[1],b[1]),min(c[1],d[1]))<min(max(a[1],b[1]),max(c[1],d[1])):overlap+=100
                if a[1]==b[1]==c[1]==d[1] and max(min(a[0],b[0]),min(c[0],d[0]))<min(max(a[0],b[0]),max(c[0],d[0])):overlap+=100
            candidate=distance+abs(a[0]-b[0])+abs(a[1]-b[1])+(20 if direction and direction!=nd else 0)+overlap
            new=(ni,nj,nd)
            if candidate<cost.get(new,float('inf')):
                cost[new]=candidate;previous[new]=state
                heuristic=abs(b[0]-end[0])+abs(b[1]-end[1])
                heapq.heappush(queue,(candidate+heuristic,candidate,new))
    raise ValueError('No clear connection route; enlarge the viewport or reposition nodes')
