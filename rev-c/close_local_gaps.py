"""Seed short, same-layer pad-to-pad routes for a subsequent KiCad DRC pass.

Operate on a trial copy. A route proposed here is accepted only after the
separate geometric DRC and connectivity checks.
"""
import argparse
import json
import math
from pathlib import Path

import pcbnew as pcb


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("board", type=Path)
    parser.add_argument("drc", type=Path)
    parser.add_argument("--stitch-ground", action="store_true")
    args = parser.parse_args()
    board = pcb.LoadBoard(str(args.board.resolve()))
    report = json.loads(args.drc.read_text(encoding="utf-8-sig"))
    pads = {pad.m_Uuid.AsString(): pad for footprint in board.GetFootprints() for pad in footprint.Pads()}
    if args.stitch_ground:
        stitch_ground(board, report, pads)
        pcb.SaveBoard(str(args.board.resolve()), board)
        return
    already = {(track.GetNetCode(), track.GetLayer(), track.GetStart().x, track.GetStart().y,
                track.GetEnd().x, track.GetEnd().y) for track in board.GetTracks()
               if not isinstance(track, pcb.PCB_VIA)}
    added = 0
    for opening in report["unconnected_items"]:
        items = opening["items"]
        if len(items) != 2 or any(item["uuid"] not in pads for item in items):
            continue
        first, second = [pads[item["uuid"]] for item in items]
        net = first.GetNet()
        if not net or not net.GetNetCode() or first.GetNetCode() != second.GetNetCode():
            continue
        name = net.GetNetname().lstrip("/")
        if name.startswith(("HSTX_", "TMDS_", "USB_D", "QSPI_", "U100_L", "U105_L", "VREG_LX")):
            continue
        shared_layers = [layer for layer in (pcb.F_Cu, pcb.B_Cu) if first.IsOnLayer(layer) and second.IsOnLayer(layer)]
        a, b = first.GetPosition(), second.GetPosition()
        dx, dy = abs(a.x-b.x), abs(a.y-b.y)
        if not shared_layers or dx+dy > pcb.FromMM(3.0) or not (dx or dy):
            continue
        if dx >= dy:
            mid = pcb.VECTOR2I(a.x + (dx-dy)*(1 if b.x>a.x else -1), a.y)
        else:
            mid = pcb.VECTOR2I(a.x, a.y + (dy-dx)*(1 if b.y>a.y else -1))
        width = 0.25 if name in {"GND", "+3V3", "+1V1", "VBAT", "SYS_RAW", "CHG_IN"} else 0.15
        for start, end in ((a, mid), (mid, b)):
            if start == end:
                continue
            layer = shared_layers[0]
            key = (net.GetNetCode(), layer, start.x, start.y, end.x, end.y)
            reverse = (*key[:2], *key[4:6], *key[2:4])
            if key in already or reverse in already:
                continue
            track = pcb.PCB_TRACK(board)
            track.SetStart(start)
            track.SetEnd(end)
            track.SetLayer(layer)
            track.SetWidth(pcb.FromMM(width))
            track.SetNet(net)
            board.Add(track)
            already.add(key)
            added += 1
    pcb.SaveBoard(str(args.board.resolve()), board)
    print(f"Proposed {added} local segments. Run DRC before retaining them.")


def stitch_ground(board, report, pads):
    """Find legal-looking short escape locations for via-to-plane connections."""
    def mm(pos):
        return pcb.ToMM(pos.x), pcb.ToMM(pos.y)

    def distance_to_segment(x, y, a, b):
        dx, dy = b[0]-a[0], b[1]-a[1]
        span = dx*dx + dy*dy
        u = min(1, max(0, ((x-a[0])*dx+(y-a[1])*dy)/span)) if span else 0
        return math.hypot(x-a[0]-u*dx, y-a[1]-u*dy)

    track_obstacles = []
    hole_obstacles = []
    for item in board.GetTracks():
        if isinstance(item, pcb.PCB_VIA):
            x, y = mm(item.GetPosition())
            hole_obstacles.append((x, y, pcb.ToMM(item.GetDrillValue())/2))
            if item.GetNetname() != "GND":
                track_obstacles.append(((x, y), (x, y), pcb.ToMM(item.GetWidth(pcb.F_Cu))/2, None))
        elif item.GetNetname() != "GND":
            track_obstacles.append((mm(item.GetStart()), mm(item.GetEnd()),
                                    pcb.ToMM(item.GetWidth())/2, item.GetLayer()))

    pad_obstacles = []
    for pad in pads.values():
        rect = pad.GetBoundingBox()
        x, y = mm(pad.GetPosition())
        drill = pad.GetDrillSize()
        if drill.x or drill.y:
            hole_obstacles.append((x, y, pcb.ToMM(max(drill.x, drill.y))/2))
        pad_obstacles.append((tuple(pcb.ToMM(v) for v in (rect.GetX(),rect.GetY(),rect.GetRight(),rect.GetBottom())),
                              pad.GetNetname(), pad.IsOnLayer(pcb.F_Cu), pad.IsOnLayer(pcb.B_Cu)))

    def rect_distance(x, y, rect):
        l, t, r, b = rect
        return math.hypot(max(l-x, 0, x-r), max(t-y, 0, y-b))

    targets = {item["uuid"] for opening in report["unconnected_items"] for item in opening["items"]
               if item["uuid"] in pads and pads[item["uuid"]].GetNetname() == "GND"}
    count = 0
    for index, uid in enumerate(sorted(targets)):
        pad = pads[uid]
        if pad.IsOnLayer(pcb.F_Cu) == pad.IsOnLayer(pcb.B_Cu):
            continue
        layer = pcb.F_Cu if pad.IsOnLayer(pcb.F_Cu) else pcb.B_Cu
        x, y = mm(pad.GetPosition())
        chosen = None
        for radius in (0.55, 0.7, 0.85, 1.0, 1.2, 1.45, 1.7):
            for offset in range(8):
                angle = math.pi*((index+offset)%8)/4
                u, v = x+radius*math.cos(angle), y+radius*math.sin(angle)
                if not (100.48 < u < 189.52 and 100.48 < v < 117.52):
                    continue
                if any(math.hypot(u-hx,v-hy)<rh+0.305 for hx,hy,rh in hole_obstacles):
                    continue
                if any(rect_distance(u,v,rect)<0.36 for rect, _, _, _ in pad_obstacles):
                    continue
                if any(distance_to_segment(u,v,a,b)<r+0.36 for a,b,r,_ in track_obstacles):
                    continue
                samples = [(x + (u-x)*i/12, y + (v-y)*i/12) for i in range(1,13)]
                if any(any(rect_distance(sx,sy,rect)<0.215 for sx,sy in samples)
                       for rect, n, top, bot in pad_obstacles if n != "GND" and (top if layer==pcb.F_Cu else bot)):
                    continue
                if any(any(distance_to_segment(sx,sy,a,b)<r+0.215 for sx,sy in samples)
                       for a,b,r,cl in track_obstacles if cl in (layer,None)):
                    continue
                chosen = u, v
                break
            if chosen:
                break
        if not chosen:
            continue
        u, v = chosen
        pos = pcb.VECTOR2I(pcb.FromMM(u), pcb.FromMM(v))
        via = pcb.PCB_VIA(board)
        via.SetPosition(pos)
        via.SetWidth(pcb.FromMM(0.45))
        via.SetDrill(pcb.FromMM(0.20))
        via.SetViaType(pcb.VIATYPE_THROUGH)
        via.SetLayerPair(pcb.F_Cu, pcb.B_Cu)
        via.SetNet(pad.GetNet())
        board.Add(via)
        track = pcb.PCB_TRACK(board)
        track.SetLayer(layer)
        track.SetWidth(pcb.FromMM(0.15))
        track.SetStart(pad.GetPosition())
        track.SetEnd(pos)
        track.SetNet(pad.GetNet())
        board.Add(track)
        hole_obstacles.append((u,v,0.10))
        count += 1
    print(f"Proposed {count} ground stitches. Refill zones and run DRC before retaining them.")


if __name__ == "__main__":
    main()
