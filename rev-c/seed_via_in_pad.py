"""Propose filled-and-capped via locations for fine-pitch open pads.

Used on scratch layouts only. The vendor must support filled and capped vias.
Check the native KiCad DRC before retaining any proposal.
"""
import argparse
import json
from pathlib import Path

import pcbnew as pcb


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("board", type=Path)
    parser.add_argument("drc", type=Path)
    args = parser.parse_args()
    board = pcb.LoadBoard(str(args.board.resolve()))
    report = json.loads(args.drc.read_text(encoding="utf-8-sig"))
    intended_refs = {"U1", "J101", "U101", "U107", "U109", "U110", "Q100", "Q101", "R2"}
    pads = {pad.m_Uuid.AsString(): (foot.GetReference(), pad)
            for foot in board.GetFootprints() for pad in foot.Pads()
            if foot.GetReference() in intended_refs}
    open_ids = {item["uuid"] for gap in report["unconnected_items"] for item in gap["items"]}
    existing = [(via.GetPosition(), via.GetNetCode()) for via in board.GetTracks()
                if isinstance(via, pcb.PCB_VIA)]
    count = 0
    for uid in sorted(open_ids & pads.keys()):
        ref, pad = pads[uid]
        name = pad.GetNetname().lstrip("/")
        if not name or name.startswith(("TMDS_", "HSTX_", "QSPI_", "ADC", "USB", "unconnected")):
            continue
        layers = [layer for layer in (pcb.F_Cu, pcb.B_Cu) if pad.IsOnLayer(layer)]
        if pad.GetDrillSize().x or len(layers)!=1:
            continue
        center = pad.GetPosition()
        if any(net == pad.GetNetCode() and (center-old).EuclideanNorm() <= pcb.FromMM(.35)
               for old, net in existing):
            continue
        shape = pad.GetEffectivePolygon(layers[0], pcb.ERROR_INSIDE)
        box = pad.GetBoundingBox()
        # Alternate the escape stations along the long axis of QFN leads.
        # Body dimensions and clearance are checked by the board's native DRC.
        sign = -1 if pad.GetNumber().isdigit() and int(pad.GetNumber()) % 2 else 1
        long_x = box.GetWidth() >= box.GetHeight()
        offset = min(pcb.FromMM(.125), (box.GetWidth() if long_x else box.GetHeight())//5)
        location = pcb.VECTOR2I(center.x + (sign*offset if long_x else 0),
                                center.y + (0 if long_x else sign*offset))
        if not shape.Contains(location):
            continue
        via = pcb.PCB_VIA(board)
        via.SetPosition(location)
        via.SetViaType(pcb.VIATYPE_THROUGH)
        via.SetLayerPair(pcb.F_Cu, pcb.B_Cu)
        via.SetWidth(pcb.FromMM(.30))
        via.SetDrill(pcb.FromMM(.15))
        via.SetNet(pad.GetNet())
        board.Add(via)
        existing.append((location,pad.GetNetCode()))
        count += 1
        print(f"{ref}:{pad.GetNumber()} {name}")
    pcb.SaveBoard(str(args.board.resolve()), board)
    print(f"Proposed {count} via-in-pad escapes.")


if __name__ == "__main__":
    main()
