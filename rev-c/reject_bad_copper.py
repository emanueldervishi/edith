"""Remove segments implicated in geometric DRC errors from a router trial.

Use on a trial directory only. The resulting board still needs a new DRC and
connectivity pass. A locked track or footprint is never removed by this tool.
"""
import argparse
import json
from pathlib import Path

import pcbnew as pcb
import wx


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("board", type=Path)
    parser.add_argument("drc", type=Path)
    parser.add_argument("--protect-board", type=Path)
    parser.add_argument("--protect-net",action="append",default=[])
    parser.add_argument("--trim-dangling", action="store_true",
                        help="Also trim flagged open trace ends no more than 0.5 mm long")
    args = parser.parse_args()
    app = wx.App(False)
    board_path = args.board.resolve()
    project_path = board_path.with_suffix(".kicad_pro")
    project = project_path.read_bytes() if project_path.exists() else None
    board = pcb.LoadBoard(str(board_path))
    report = json.loads(args.drc.read_text(encoding="utf-8-sig"))
    tracks = {track.m_Uuid.AsString(): track for track in board.GetTracks()}
    protected = set()
    if args.protect_board:
        known_good = pcb.LoadBoard(str(args.protect_board.resolve()))
        protected.update(item.m_Uuid.AsString() for item in known_good.GetTracks())
    rejected = {}
    for violation in report["violations"]:
        dangling = args.trim_dangling and violation["type"]=="track_dangling"
        if violation["severity"] != "error" and not dangling:
            continue
        candidates = [tracks[item["uuid"]] for item in violation["items"] if item["uuid"] in tracks]
        if any(copper.m_Uuid.AsString() in rejected for copper in candidates):
            continue
        options = [copper for copper in candidates
                   if not copper.IsLocked() and copper.m_Uuid.AsString() not in protected
                   and copper.GetNetname().lstrip("/") not in args.protect_net]
        if dangling:
            options = [copper for copper in options
                       if not isinstance(copper, pcb.PCB_VIA) and copper.GetLength()<=pcb.FromMM(.5)]
        if not options:
            print(f"No unlocked segment to remove for {violation['type']}")
            continue
        # Prefer dropping a short segment to a through via, which can serve
        # tracks on several layers. Geometry must be rechecked after removal.
        victim = min(options, key=lambda item: (isinstance(item, pcb.PCB_VIA), item.GetLength()))
        rejected[victim.m_Uuid.AsString()] = victim
    for copper in rejected.values():
        board.Remove(copper)
    if rejected:
        pcb.SaveBoard(str(args.board.resolve()), board)
        board = pcb.LoadBoard(str(args.board.resolve()))
        board.BuildConnectivity()
        pcb.ZONE_FILLER(board).Fill(board.Zones())
        pcb.SaveBoard(str(args.board.resolve()), board)
    if project is not None and project_path.read_bytes() != project:
        project_path.write_bytes(project)
    print(f"Removed {len(rejected)} implicated tracks/vias.")


if __name__ == "__main__":
    main()
