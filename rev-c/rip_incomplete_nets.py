"""Reset selected routing on a scratch copy so congested gaps can be retried."""
import argparse
import json
from pathlib import Path

import pcbnew as pcb


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("pcb",type=Path)
    parser.add_argument("drc",type=Path)
    parser.add_argument("--net",action="append",required=True)
    args=parser.parse_args()
    board=pcb.LoadBoard(str(args.pcb.resolve()))
    report=json.loads(args.drc.read_text(encoding="utf-8-sig"))
    index={item.m_Uuid.AsString():item for item in board.GetTracks()}
    index.update({p.m_Uuid.AsString():p for f in board.GetFootprints() for p in f.Pads()})
    incomplete={index[item["uuid"]].GetNetname().lstrip("/")
                for gap in report["unconnected_items"] for item in gap["items"]
                if item["uuid"] in index}
    requested=set(args.net)
    if requested-incomplete:
        raise SystemExit("Only nets with a measured open can be reset: "+", ".join(sorted(requested-incomplete)))
    count=0
    for track in tuple(board.GetTracks()):
        if track.GetNetname().lstrip("/") in requested and not track.IsLocked():
            board.Remove(track)
            count+=1
    pcb.SaveBoard(str(args.pcb.resolve()),board)
    print(f"Released {count} track/via items on {len(requested)} incomplete nets.")


if __name__=="__main__":
    main()
