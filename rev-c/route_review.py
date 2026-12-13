"""Report routing coverage, video trace totals, and power widths from a PCB."""
import argparse
from collections import defaultdict
import json
from pathlib import Path

import pcbnew as pcb


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("pcb")
    parser.add_argument("--placement-report", type=Path)
    args = parser.parse_args()
    board = pcb.LoadBoard(args.pcb)
    if args.placement_report:
        write_placement(args.placement_report, board)
    lengths = defaultdict(lambda: defaultdict(float))
    widths = defaultdict(list)
    vias = defaultdict(int)
    for copper in board.GetTracks():
        net = copper.GetNetname().lstrip("/")
        if isinstance(copper, pcb.PCB_VIA):
            vias[net] += 1
        else:
            lengths[net][board.GetLayerName(copper.GetLayer())] += pcb.ToMM(copper.GetLength())
            widths[net].append(pcb.ToMM(copper.GetWidth()))
    print(f"{board.GetCopperLayerCount()} copper layers, {sum(vias.values())} vias, "
          f"{sum(map(len,widths.values()))} track segments.")
    print("Video segment totals in mm. Totals include ESD branches and exclude vertical via length.")
    print("Lane   HSTX + / -    TMDS + / -    HSTX layers + / -              TMDS layers + / -")
    for lane in ("D0", "CK", "D2", "D1"):
        nets = [f"{interface}_{lane}_{polarity}"
                for interface in ("HSTX", "TMDS") for polarity in ("P", "N")]
        total = [sum(lengths[net].values()) for net in nets]
        layers = ["+".join(lengths[net]) or "-" for net in nets]
        print(f"{lane:4}  {total[0]:6.2f}/{total[1]:6.2f}  {total[2]:6.2f}/{total[3]:6.2f}  "
              f"{layers[0]:11}/{layers[1]:11}  {layers[2]:11}/{layers[3]}")
    print("Power trace width range, mm (neck-downs included):")
    for net in ("VBAT", "SYS_RAW", "+3V3", "+1V1", "+5V_SYS", "U100_L1", "U100_L2", "U105_L1", "U105_L2"):
        if widths[net]:
            print(f"  {net:9} {min(widths[net]):.3f} to {max(widths[net]):.3f}, {vias[net]} vias")
        else:
            print(f"  {net:9} no tracks")


def write_placement(path, board):
    footprints = []
    for footprint in sorted(board.GetFootprints(), key=lambda f: f.GetReference()):
        box = footprint.GetBoundingBox(False, False)
        bounds = [pcb.ToMM(v) for v in (box.GetX(), box.GetY(), box.GetRight(), box.GetBottom())]
        footprints.append([footprint.GetReference(), "B" if footprint.IsFlipped() else "F", bounds])
    outline = [shape for shape in board.GetDrawings() if shape.GetLayer() == pcb.Edge_Cuts]
    if not outline or any(shape.GetShape() != pcb.SHAPE_T_SEGMENT for shape in outline):
        raise ValueError("Expected the straight Edge.Cuts segments used by this board outline")
    points = [point for shape in outline for point in (shape.GetStart(), shape.GetEnd())]
    xs, ys = [pos.x for pos in points], [pos.y for pos in points]
    path.write_text(json.dumps({
        "status": "PARTLY ROUTED / NOT FOR FABRICATION",
        "outline_mm": [pcb.ToMM(max(xs)-min(xs)), pcb.ToMM(max(ys)-min(ys))],
        "thickness_mm": round(pcb.ToMM(board.GetDesignSettings().GetBoardThickness()),2),
        "footprints": len(footprints),
        "tracks": sum(not isinstance(item, pcb.PCB_VIA) for item in board.GetTracks()),
        "vias": sum(isinstance(item, pcb.PCB_VIA) for item in board.GetTracks()),
        "placements": footprints,
    }, indent=2)+"\n")


if __name__ == "__main__":
    main()
