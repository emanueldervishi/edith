"""Connect isolated outer ground pours to the In1 reference plane."""
import argparse
import math
from pathlib import Path

import pcbnew as pcb


def xy(point):
    return pcb.ToMM(point.x),pcb.ToMM(point.y)


def point(x,y):
    return pcb.VECTOR2I(pcb.FromMM(x),pcb.FromMM(y))


def distance(x,y,start,end):
    ax,ay=start
    dx,dy=end[0]-ax,end[1]-ay
    s=dx*dx+dy*dy
    t=max(0,min(1,((x-ax)*dx+(y-ay)*dy)/s)) if s else 0
    return math.hypot(x-ax-t*dx,y-ay-t*dy)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("board",type=Path)
    args=parser.parse_args()
    board=pcb.LoadBoard(str(args.board.resolve()))
    ground=next(zone for zone in board.Zones() if zone.GetNetname()=="GND" and zone.GetLayer()==pcb.In1_Cu)
    reference=ground.GetFilledPolysList(pcb.In1_Cu)
    ground_holes=[]
    holes=[]
    traces=[]
    pads=[]
    for copper in board.GetTracks():
        if isinstance(copper,pcb.PCB_VIA):
            x,y=xy(copper.GetPosition())
            holes.append((x,y,pcb.ToMM(copper.GetDrillValue())/2))
            if copper.GetNetname()=="GND":
                ground_holes.append(copper.GetPosition())
            else:
                traces.append(((x,y),(x,y),pcb.ToMM(copper.GetWidth(pcb.F_Cu))/2))
        elif copper.GetNetname()!="GND":
            traces.append((xy(copper.GetStart()),xy(copper.GetEnd()),pcb.ToMM(copper.GetWidth())/2))
    keepouts=[]
    for foot in board.GetFootprints():
        for zone in foot.Zones():
            if zone.GetIsRuleArea() and zone.GetDoNotAllowVias():
                b=zone.GetBoundingBox()
                keepouts.append(tuple(pcb.ToMM(v) for v in (b.GetX(),b.GetY(),b.GetRight(),b.GetBottom())))
        for pad in foot.Pads():
            b=pad.GetBoundingBox()
            pads.append(tuple(pcb.ToMM(v) for v in (b.GetX(),b.GetY(),b.GetRight(),b.GetBottom())))
            if pad.GetDrillSize().x:
                holes.append((*xy(pad.GetPosition()),pcb.ToMM(max(pad.GetDrillSize().x,pad.GetDrillSize().y))/2))
                if pad.GetNetname()=="GND":
                    ground_holes.append(pad.GetPosition())

    def box_near(x,y,rect,gap):
        l,t,r,b=rect
        return l-gap<x<r+gap and t-gap<y<b+gap

    count=0
    for zone in board.Zones():
        layer=zone.GetLayer()
        if zone.GetNetname()!="GND" or layer not in (pcb.F_Cu,pcb.B_Cu):
            continue
        filled=zone.GetFilledPolysList(layer)
        for i in range(filled.OutlineCount()):
            if any(filled.Contains(hole,i) for hole in ground_holes):
                continue
            bb=filled.COutline(i).BBox()
            l,t,r,b=[pcb.ToMM(v) for v in (bb.GetX(),bb.GetY(),bb.GetRight(),bb.GetBottom())]
            candidates=[(x/5,y/5) for x in range(math.ceil(l*5),math.floor(r*5)+1)
                        for y in range(math.ceil(t*5),math.floor(b*5)+1)]
            candidates.sort(key=lambda p:math.hypot(p[0]-(l+r)/2,p[1]-(t+b)/2))
            for x,y in candidates:
                pos=point(x,y)
                if not filled.Contains(pos,i) or not reference.Contains(pos):
                    continue
                if not (100.5<x<189.5 and 100.5<y<117.5):
                    continue
                if any(math.hypot(x-u,y-v)<h+.315 for u,v,h in holes):
                    continue
                if any(box_near(x,y,rect,.365) for rect in pads+keepouts):
                    continue
                if any(distance(x,y,a,b)<radius+.366 for a,b,radius in traces
                       if min(a[0],b[0])-.7<x<max(a[0],b[0])+.7
                       and min(a[1],b[1])-.7<y<max(a[1],b[1])+.7):
                    continue
                via=pcb.PCB_VIA(board)
                via.SetPosition(pos)
                via.SetViaType(pcb.VIATYPE_THROUGH)
                via.SetLayerPair(pcb.F_Cu,pcb.B_Cu)
                via.SetWidth(pcb.FromMM(.45))
                via.SetDrill(pcb.FromMM(.20))
                via.SetNet(ground.GetNet())
                board.Add(via)
                ground_holes.append(pos)
                holes.append((x,y,.10))
                count+=1
                break
    pcb.SaveBoard(str(args.board.resolve()),board)
    print(f"Proposed {count} ground-pour stitches.")


if __name__=="__main__":
    main()
