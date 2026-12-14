"""Propose copper only for open KiCad DRC connections on a scratch board."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import subprocess

import pcbnew as pcb


LAYERS = (pcb.F_Cu, pcb.In2_Cu, pcb.B_Cu)
STEP = .04
LEFT, TOP, RIGHT, BOTTOM = 100.0, 100.0, 190.0, 118.0
CORE = {"+1V1", "+3V3", "SYS_RAW", "XIN", "XOUT", "FLASH_SS", "QSPI_SCLK", "QSPI_SD0"}
VIDEO = ("HSTX_", "TMDS_")


def xy(point):
    return pcb.ToMM(point.x), pcb.ToMM(point.y)


def vec(x, y):
    return pcb.VECTOR2I(pcb.FromMM(x), pcb.FromMM(y))


def rectangle(item):
    box = item.GetBoundingBox()
    return pcb.ToMM(box.GetX()), pcb.ToMM(box.GetY()), pcb.ToMM(box.GetRight()), pcb.ToMM(box.GetBottom())


def mask(item):
    return sum(1 << i for i, layer in enumerate(LAYERS) if item.IsOnLayer(layer))


def shape_rows(board, pads, net, exact_pads, movable, move_vias):
    all_layers=(1<<len(LAYERS))-1
    for pad in pads:
        l, t, r, b = rectangle(pad)
        layers = mask(pad) if pad.GetNetCode() != net else 0
        if exact_pads and mask(pad):
            for i,layer in enumerate(LAYERS):
                if not pad.IsOnLayer(layer):
                    continue
                geometry=pad.GetEffectivePolygon(layer,pcb.ERROR_OUTSIDE)
                for n in range(geometry.OutlineCount()):
                    vertices=list(geometry.COutline(n).CPoints())
                    yield (2, layers & (1<<i), l,t,r,b,0,0,len(vertices),
                           *(coordinate for vertex in vertices for coordinate in xy(vertex)))
        else:
            yield (0, layers, l, t, r, b, 0, 0)
        drill = pad.GetDrillSize()
        if drill.x and drill.y:
            cx, cy = xy(pad.GetPosition())
            radius = pcb.ToMM(min(drill.x, drill.y))/2
            offset = (pcb.ToMM(max(drill.x, drill.y))/2-radius)
            angle = math.radians(pad.GetOrientationDegrees())+(math.pi/2 if drill.y>drill.x else 0)
            dx, dy = offset*math.cos(angle), -offset*math.sin(angle)
            yield (1, all_layers, cx-dx, cy-dy, cx+dx, cy+dy, radius+.12, radius)
    for item in board.GetTracks():
        foreign = item.GetNetCode() != net
        if isinstance(item, pcb.PCB_VIA):
            x, y = xy(item.GetPosition())
            radius = pcb.ToMM(item.GetWidth(pcb.F_Cu))/2
            unprotected = foreign and move_vias and item.GetNetname().lstrip("/") in movable and not item.IsLocked()
            yield (11 if unprotected else 1, all_layers if foreign else 0,
                   x, y, x, y, radius, pcb.ToMM(item.GetDrillValue())/2)
        elif foreign and item.GetLayer() in LAYERS:
            x, y = xy(item.GetStart())
            u, v = xy(item.GetEnd())
            unprotected = item.GetNetname().lstrip("/") in movable and not item.IsLocked()
            yield (11 if unprotected else 1, 1 << LAYERS.index(item.GetLayer()),
                   x, y, u, v, pcb.ToMM(item.GetWidth())/2, 0)
    zones = list(board.Zones())+[zone for foot in board.GetFootprints() for zone in foot.Zones()]
    for zone in zones:
        if zone.GetIsRuleArea() and (zone.GetDoNotAllowTracks() or zone.GetDoNotAllowVias()):
            yield (0, all_layers if zone.GetDoNotAllowVias() else mask(zone), *rectangle(zone), 0, 0)


def terminals(item):
    layers = [i for i, layer in enumerate(LAYERS) if item.IsOnLayer(layer)]
    if isinstance(item, pcb.PCB_VIA):
        x, y = xy(item.GetPosition())
        return [(x,y,i) for i in layers]
    if isinstance(item, pcb.PAD):
        x,y = xy(item.GetPosition())
        l,t,r,b = rectangle(item)
        result=[]
        for i in layers:
            outline = item.GetEffectivePolygon(LAYERS[i],pcb.ERROR_INSIDE)
            # An oblong pad can escape at a copper tip even when an adjacent
            # connector row blocks a path starting at its center.
            for xx,yy in ((x,y),((l+x)/2,y),((r+x)/2,y),(x,(t+y)/2),(x,(b+y)/2)):
                if outline.Contains(vec(xx,yy)):
                    result.append((xx,yy,i))
        return result
    if isinstance(item, pcb.PCB_TRACK):
        x,y = xy(item.GetStart())
        u,v = xy(item.GetEnd())
        samples = min(10,max(1,math.ceil(math.hypot(u-x,v-y)/.4)))
        return [(x+(u-x)*j/samples,y+(v-y)*j/samples,i)
                for j in range(samples+1) for i in layers]
    return []


def snapped(point):
    x,y,z = point
    return (int(math.floor((x-LEFT)/STEP+.5)),int(math.floor((y-TOP)/STEP+.5)),z)


def width_for(name):
    if name in ("SYS_RAW", "VBAT", "CHG_IN", "+5V_IN"):
        return .23
    if name in ("+1V1", "+3V3", "+5V_SYS", "+5V_HDMI"):
        return .18
    return .112 if name.startswith(VIDEO) else .15


def connected_terminals(item, connectivity):
    walked = {item.m_Uuid.AsString()}
    queue = [item]
    result = terminals(item)
    for anchor in queue:
        if len(walked)>=160:
            break
        for neighbor in [*connectivity.GetConnectedTracks(anchor), *connectivity.GetConnectedPads(anchor)]:
            uid = neighbor.m_Uuid.AsString()
            if uid in walked or neighbor.GetNetCode()!=item.GetNetCode():
                continue
            walked.add(uid)
            queue.append(neighbor)
            result.extend(terminals(neighbor))
    unique = {snapped(point):point for point in result}
    return list(unique.values())


def search(executable, board, pads, a, b, width, first, last, fine, via_size, movable, move_vias, clearances):
    if not first or not last:
        return []
    source, goal = {snapped(t):t for t in first}, {snapped(t):t for t in last}
    if source.keys() & goal.keys():
        return []
    shapes = list(shape_rows(board, pads, a.GetNetCode(), fine, movable, move_vias))
    rows = [(LEFT,TOP,RIGHT,BOTTOM,STEP,width,.007 if fine else .015,via_size[0]/2,via_size[1]/2,*clearances,
             len(LAYERS),len(shapes),len(first),len(last)),
            *shapes, *first, *last]
    data = "\n".join(" ".join(map(str,item)) for item in rows)
    response = subprocess.run([str(executable)], input=data, text=True, capture_output=True,
                              check=True, timeout=18)
    path = [(float(x),float(y),int(z)) for x,y,z in (line.split() for line in response.stdout.splitlines())]
    if not path:
        return []
    def nearest(endpoint, candidates):
        return min((point for point in candidates if point[2]==endpoint[2]),
                   key=lambda point: math.dist(point[:2],endpoint[:2]))
    return [source.get(snapped(path[0]),nearest(path[0],first)),*path,
            goal.get(snapped(path[-1]),nearest(path[-1],last))]


def insert(board, net, path, width, via_size):
    via_positions = set()
    for (x,y,z), (u,v,t) in zip(path,path[1:]):
        if z == t and (x,y)!=(u,v):
            track = pcb.PCB_TRACK(board)
            track.SetStart(vec(x,y))
            track.SetEnd(vec(u,v))
            track.SetLayer(LAYERS[z])
            track.SetWidth(pcb.FromMM(width))
            track.SetNet(net)
            board.Add(track)
        elif z != t and (x,y) not in via_positions:
            via = pcb.PCB_VIA(board)
            via.SetPosition(vec(x,y))
            via.SetViaType(pcb.VIATYPE_THROUGH)
            via.SetLayerPair(pcb.F_Cu,pcb.B_Cu)
            via.SetWidth(pcb.FromMM(via_size[0]))
            via.SetDrill(pcb.FromMM(via_size[1]))
            via.SetNet(net)
            board.Add(via)
            via_positions.add((x,y))


def main():
    global STEP,LAYERS
    parser = argparse.ArgumentParser()
    parser.add_argument("board",type=Path)
    parser.add_argument("drc",type=Path)
    parser.add_argument("solver",type=Path)
    parser.add_argument("--limit",type=int,default=100)
    parser.add_argument("--short-first",action="store_true")
    parser.add_argument("--use-islands",action="store_true")
    parser.add_argument("--fine",action="store_true")
    parser.add_argument("--net",action="append",help="Limit search to named open nets")
    parser.add_argument("--small-vias", action="store_true", help="Use 0.35 mm vias with 0.15 mm drills")
    parser.add_argument("--movable-net", action="append", default=[],
                        help="Allow proposals crossing these traces so a later pass can reroute them")
    parser.add_argument("--move-vias",action="store_true")
    args = parser.parse_args()
    via_size = (.35,.15) if args.small_vias else (.45,.20)
    movable = set(args.movable_net)
    if args.fine:
        STEP = .025
    project = json.loads(args.board.with_suffix(".kicad_pro").read_text(encoding="utf-8-sig"))
    rule_clearance = project["board"]["design_settings"]["rules"]
    clearances = (max(float(rule_clearance["min_clearance"]),
                      *(float(netclass["clearance"]) for netclass in project["net_settings"]["classes"])),
                  float(rule_clearance["min_hole_clearance"]))
    board = pcb.LoadBoard(str(args.board.resolve()))
    if board.GetCopperLayerCount()==6:
        LAYERS=(pcb.F_Cu,pcb.In2_Cu,pcb.In3_Cu,pcb.B_Cu)
    pads = [pad for foot in board.GetFootprints() for pad in foot.Pads()]
    items = {item.m_Uuid.AsString():item for item in [*pads,*board.GetTracks()]}
    report = json.loads(args.drc.read_text(encoding="utf-8-sig"))
    choices = []
    if args.use_islands:
        board.BuildConnectivity()
        connectivity=board.GetConnectivity()
    for gap in report["unconnected_items"]:
        pair = [items.get(item["uuid"]) for item in gap["items"]]
        if len(pair)!=2 or any(item is None for item in pair):
            continue
        a,b = pair
        if a.GetNetCode()!=b.GetNetCode() or not a.GetNetCode():
            continue
        name = a.GetNetname().lstrip("/")
        if args.net and name not in args.net:
            continue
        distance = math.dist(xy(a.GetPosition()),xy(b.GetPosition()))
        priority = (distance if args.short_first else (0 if name in CORE else 1),distance)
        original_a, original_b = terminals(a), terminals(b)
        if args.use_islands and original_a and original_b:
            first, last = connected_terminals(a,connectivity), connected_terminals(b,connectivity)
            p,q = xy(a.GetPosition()),xy(b.GetPosition())
            first = sorted(first,key=lambda t:math.dist(t[:2],q))[:28]
            last = sorted(last,key=lambda t:math.dist(t[:2],p))[:28]
        else:
            first,last=original_a,original_b
        choices.append((priority,name,a,b,first,last))
    result = Counter()
    for _,name,a,b,first,last in sorted(choices,key=lambda entry:entry[0])[:args.limit]:
        width = width_for(name)
        if args.fine:
            width = .15 if name in {"+1V1","+3V3","+5V_HDMI"} else min(width,.112)
        path = search(args.solver.resolve(),board,pads,a,b,width,first,last,args.fine,via_size,movable,args.move_vias,
                      clearances)
        if not path:
            continue
        insert(board,a.GetNet(),path,width,via_size)
        result[name] += 1
    pcb.SaveBoard(str(args.board.resolve()),board)
    print("Proposed",sum(result.values()),"open routes:",dict(result))


if __name__=="__main__":
    main()
