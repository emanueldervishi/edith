"""Try small via position changes on a trial PCB, then verify in KiCad."""
import argparse
import json
import math
from pathlib import Path

import pcbnew as pcb


def xy(point):
    return pcb.ToMM(point.x), pcb.ToMM(point.y)


def distance(point, start, end):
    x, y = point
    a, b = start
    dx, dy = end[0]-a, end[1]-b
    length = dx*dx+dy*dy
    u = min(1,max(0,((x-a)*dx+(y-b)*dy)/length)) if length else 0
    return math.hypot(x-a-u*dx,y-b-u*dy)


def rectangle(pad):
    rect=pad.GetBoundingBox()
    return tuple(pcb.ToMM(v) for v in (rect.GetX(),rect.GetY(),rect.GetRight(),rect.GetBottom()))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("board",type=Path)
    parser.add_argument("report",type=Path)
    args=parser.parse_args()
    board=pcb.LoadBoard(str(args.board.resolve()))
    report=json.loads(args.report.read_text(encoding="utf-8-sig"))
    items={track.m_Uuid.AsString():track for track in board.GetTracks()}
    targets={item["uuid"] for violation in report["violations"] if violation["type"]=="hole_clearance"
             for item in violation["items"] if isinstance(items.get(item["uuid"]),pcb.PCB_VIA)}
    footprints=list(board.GetFootprints())
    candidates=sorted(((dx,dy) for dx in range(-12,13) for dy in range(-12,13) if dx or dy),
                      key=lambda d:d[0]**2+d[1]**2)
    for uid in sorted(targets):
        via=items[uid]
        if via.IsLocked():
            continue
        net=via.GetNetCode()
        origin=via.GetPosition()
        ox,oy=xy(origin)
        radius=pcb.ToMM(via.GetWidth(pcb.F_Cu))/2
        drill=pcb.ToMM(via.GetDrillValue())/2
        foreign_gap=max(.127+radius,.25+drill)+.002
        traces=[]
        holes=[]
        attached=[]
        for item in items.values():
            if item.m_Uuid.AsString()==uid:
                continue
            if isinstance(item,pcb.PCB_VIA):
                x,y=xy(item.GetPosition())
                if abs(x-ox)<1 and abs(y-oy)<1:
                    other_radius=pcb.ToMM(item.GetWidth(pcb.F_Cu))/2
                    hole=pcb.ToMM(item.GetDrillValue())/2
                    ring=other_radius+foreign_gap if item.GetNetCode()!=net else 0
                    holes.append((x,y,max(ring,drill+hole+.202)))
            else:
                a,b=xy(item.GetStart()),xy(item.GetEnd())
                if item.GetNetCode()==net:
                    if item.GetStart()==origin or item.GetEnd()==origin:
                        attached.append(item)
                elif min(a[0],b[0])-.6<ox<max(a[0],b[0])+.6 and min(a[1],b[1])-.6<oy<max(a[1],b[1])+.6:
                    traces.append((a,b,pcb.ToMM(item.GetWidth())/2+foreign_gap))
        pads=[]
        for footprint in footprints:
            for pad in footprint.Pads():
                l,t,r,b=rectangle(pad)
                if l-.65<ox<r+.65 and t-.65<oy<b+.65:
                    pads.append((l,t,r,b,foreign_gap if pad.GetNetCode()!=net else radius+.002))
        for dx,dy in candidates:
            x,y=ox+dx*.005,oy+dy*.005
            if any(math.hypot(x-a,y-b)<r for a,b,r in holes):
                continue
            if any(distance((x,y),a,b)<n for a,b,n in traces):
                continue
            if any(math.hypot(max(l-x,x-r,0),max(t-y,y-b,0))<gap for l,t,r,b,gap in pads):
                continue
            pos=pcb.VECTOR2I(pcb.FromMM(x),pcb.FromMM(y))
            via.SetPosition(pos)
            for track in attached:
                if track.GetStart()==origin:
                    track.SetStart(pos)
                if track.GetEnd()==origin:
                    track.SetEnd(pos)
            print(f"{via.GetNetname()} via from ({ox:.3f}, {oy:.3f}) to ({x:.3f}, {y:.3f})")
            break
    pcb.SaveBoard(str(args.board.resolve()),board)


if __name__=="__main__":
    main()
