"""Exchange Rev C routing with a local Specctra router using KiCad's Python."""
import argparse
import json
from pathlib import Path
import re
import shutil

import pcbnew as pcb
import wx

POWER_WIDTHS = {
    "PowerFeed": (0.35, ("+3V3", "/SYS_RAW", "/VBAT", "/CHG_IN", "/+5V_IN")),
    "LocalSupply": (0.25, ("+1V1", "/+5V_SYS", "/VREG_LX", "/U100_L1", "/U100_L2",
                           "/U105_L1", "/U105_L2", "/SPK_P", "/SPK_N")),
}


def bounds(item):
    box = item.GetBoundingBox(False, False) if isinstance(item, pcb.FOOTPRINT) else item.GetBoundingBox()
    return tuple(pcb.ToMM(v) for v in (box.GetX(), box.GetY(), box.GetRight(), box.GetBottom()))


def move_center(footprint, x, y):
    left, top, right, bottom = bounds(footprint)
    footprint.Move(pcb.VECTOR2I(pcb.FromMM(x-(left+right)/2), pcb.FromMM(y-(top+bottom)/2)))


def placement_refinement(board):
    """Place the converter inductors and bring local support closer to its owner."""
    footprints = {footprint.GetReference(): footprint for footprint in board.GetFootprints()}
    camera = footprints["J101"]
    camera.SetOrientationDegrees(camera.GetOrientationDegrees() + 180)
    move_center(camera, 159, 114)
    move_center(footprints["L100"], 140.50, 106.65)
    move_center(footprints["L101"], 156.25, 102.75)
    keep_core = {f"{prefix}{index}" for prefix in ("R", "C") for index in range(1, 20)}
    fixed = [f for ref, f in footprints.items() if f.GetLayer() == pcb.F_Cu or ref in keep_core]
    occupied = [bounds(f) for f in fixed if f.GetLayer() == pcb.B_Cu]
    occupied.extend(bounds(pad) for f in fixed for pad in f.Pads() if pad.GetDrillSize().x)
    local = {
        "U100": "C140 C141 C142",
        "U105": "C143 C144 C145 F101",
        "U104": "C130 C131 C132 R130 R131",
        "J101": "U106 U107 U108 C150 C151 C152 C153 C154 C155 C156 C157 R104 R105 R106 R132 FB100 D100",
        "U101": "R100 R101 C105 C106 C107 TP100 TP101 TP102 TP103 TP104",
        "J102": "C104 R120 R121 R122 R123 R124 R125 Q100 Q101",
        "U109": "C159 C160 R133 R134",
        "U110": "C161 C162 R135 R136 R138 R139",
        "MIC100": "C158",
        "SW101": "R137",
    }
    owner = {ref: group for group, refs in local.items() for ref in refs.split()}
    fixed_names = {f.GetReference() for f in fixed}
    movable = sorted((f for ref, f in footprints.items() if ref not in fixed_names),
                     key=lambda f: (f.GetReference() in owner,
                                    -(bounds(f)[2]-bounds(f)[0])*(bounds(f)[3]-bounds(f)[1]),
                                    f.GetReference()))
    anchors = {}
    for f in fixed:
        for pad in f.Pads():
            name = pad.GetNetname()
            if name and name != "GND":
                point = pad.GetPosition()
                anchors.setdefault(name, []).append((pcb.ToMM(point.x), pcb.ToMM(point.y)))
    grid = [(108+x/2, 101+y/2) for x in range(162) for y in range(33)]
    for f in movable:
        ref = f.GetReference()
        box = bounds(f)
        half_w, half_h = (box[2]-box[0])/2, (box[3]-box[1])/2
        goal = footprints.get(owner.get(ref))
        positions = [(pcb.ToMM(goal.GetPosition().x), pcb.ToMM(goal.GetPosition().y))] if goal else []
        nets = {pad.GetNetname() for pad in f.Pads()} - {"GND", "+3V3", "/SYS_RAW", ""}

        def rank(point):
            x, y = point
            dists = [min(abs(x-u)+abs(y-v) for u, v in anchors[net])
                     for net in nets if net in anchors]
            return 3*sum(abs(x-u)+abs(y-v) for u, v in positions)+sum(dists)+0.005*(x+y)

        for x, y in sorted(grid, key=rank):
            l, t, r, b = x-half_w, y-half_h, x+half_w, y+half_h
            if l < 107.5 or t < 100.5 or r > 189.5 or b > 117.5:
                continue
            if any(l < ox1+.32 and r > ox0-.32 and t < oy1+.32 and b > oy0-.32
                   for ox0, oy0, ox1, oy1 in occupied):
                continue
            move_center(f, x, y)
            occupied.append(bounds(f))
            for pad in f.Pads():
                if pad.GetNetname() in nets:
                    pos = pad.GetPosition()
                    anchors.setdefault(pad.GetNetname(), []).append((pcb.ToMM(pos.x), pcb.ToMM(pos.y)))
            break
        else:
            raise RuntimeError(f"No placement for {ref}")


def configure_power_classes(text):
    start = text.index("(class kicad_default")
    rules = text.index("(circuit", start)
    default_preamble = text[start:rules]
    via = re.search(r'\(use_via ("[^"]+")\)', text[rules:]).group(1)
    extra = []
    for name, (width, nets) in POWER_WIDTHS.items():
        for net in nets:
            default_preamble, count = re.subn(rf"(?<=\s){re.escape(net)}(?=\s)", "", default_preamble)
            if count != 1:
                raise RuntimeError(f"Unexpected DSN membership for {net}")
        extra.append(f"(class {name} {' '.join(nets)} (circuit (use_via {via})) "
                     f"(rule (width {round(width*1000)}) (clearance 127)))")
    text = text[:start] + default_preamble + text[rules:]
    end = text.index("\n  )\n  (wiring", start)
    return text[:end] + "\n    " + "\n    ".join(extra) + text[end:]


def remove_outer_dsn_planes(text):
    # The native board retains its zones. The router gets the inner reference
    # plane only so the outer layers are available for signal routing.
    return re.sub(r"    \(plane GND \(polygon (?:F|B)\.Cu\b[^)]*\)\s*\)\n", "", text)


def seed_switch_loops(board):
    """Route each converter's inductor on the component layer before signal routing."""
    footprints = {f.GetReference(): f for f in board.GetFootprints()}

    def terminal(ref, number):
        return next(pad for pad in footprints[ref].Pads() if pad.GetNumber() == number)

    for controller, inductor, center in (
        ("U100", "L100", (140.50, 106.65)),
        ("U105", "L101", (156.25, 103.10)),
    ):
        footprint = footprints[inductor]
        footprint.SetOrientationDegrees(90)
        move_center(footprint, *center)
        for source_pin, load_pin in (("4", "1"), ("2", "2")):
            source = terminal(controller, source_pin)
            load = terminal(inductor, load_pin)
            if source.GetNetCode() != load.GetNetCode():
                raise RuntimeError(f"Inductor mismatch on {controller}:{source_pin}")
            start, end = source.GetPosition(), load.GetPosition()
            knee = end.x + abs(end.y-start.y) + pcb.FromMM(0.35)
            corners = (start, pcb.VECTOR2I(knee, start.y),
                       pcb.VECTOR2I(end.x+pcb.FromMM(0.35), end.y), end)
            if knee >= start.x:
                raise RuntimeError("Insufficient switch breakout space")
            for u, v in zip(corners, corners[1:]):
                if u == v:
                    continue
                track = pcb.PCB_TRACK(board)
                track.SetStart(u)
                track.SetEnd(v)
                track.SetWidth(pcb.FromMM(0.25))
                track.SetLayer(pcb.F_Cu)
                track.SetNet(source.GetNet())
                track.SetLocked(True)
                board.Add(track)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("workspace", type=Path)
    parser.add_argument("--import-session", type=Path)
    parser.add_argument("--resume-pcb", type=Path)
    parser.add_argument("--refill", action="store_true")
    parser.add_argument("--outer-ground", action="store_true",
                        help="Add grounded outer pours to the digital/power area, away from TMDS")
    parser.add_argument("--refine-placement", action="store_true")
    parser.add_argument("--six-layer", action="store_true", help="Test four signal layers and two reference planes")
    parser.add_argument("--seed-switch-loops", action="store_true")
    args = parser.parse_args()
    source = Path(__file__).resolve().parent / "kicad"
    target = args.workspace.resolve()
    target.mkdir(parents=True, exist_ok=True)
    app = wx.App(False)
    # KiCad 9's exporter emits a harmless nonclosed-outline wx assertion
    # while serializing some copper shapes. Check the output before use.
    wx.DisableAsserts()
    board_path = target / "edith-hdmi.kicad_pcb"
    if not args.import_session and not args.refill:
        for name in ("edith-hdmi.kicad_sch", "fp-lib-table", "sym-lib-table"):
            shutil.copy2(source / name, target / name)
        for lib in source.glob("*.kicad_sym"):
            shutil.copy2(lib, target / lib.name)
        shutil.copytree(source / "Edith.pretty", target / "Edith.pretty", dirs_exist_ok=True)
        project_dir = args.resume_pcb.resolve().parent if args.resume_pcb else source
        project = json.loads((project_dir / "edith-hdmi.kicad_pro").read_text())
        rules = project["board"]["design_settings"]["rules"]
        rules.update(min_clearance=0.127, min_hole_to_hole=0.20, min_via_diameter=0.45,
                     min_track_width=0.11)
        default = project["net_settings"]["classes"][0]
        default.update(clearance=0.127, via_diameter=0.45, via_drill=0.20)
        if args.refine_placement and not args.resume_pcb:
            net_settings = project["net_settings"]
            for priority, (name, (width, nets)) in enumerate(POWER_WIDTHS.items()):
                net_settings["classes"].append(dict(default, name=name, priority=priority, track_width=width))
                net_settings["netclass_patterns"].extend({"pattern": net, "netclass": name} for net in nets)
        board = pcb.LoadBoard(str(args.resume_pcb.resolve() if args.resume_pcb else source / board_path.name))
        if args.refine_placement:
            placement_refinement(board)
        if args.seed_switch_loops:
            if not args.refine_placement:
                parser.error("--seed-switch-loops requires --refine-placement")
            seed_switch_loops(board)
        for zone in tuple(board.Zones()):
            if zone.GetLayer() == pcb.In2_Cu:
                if not args.six_layer:
                    board.Remove(zone)
                else:
                    board.SetCopperLayerCount(6)
                    zone.SetLayer(pcb.In4_Cu)
        pcb.SaveBoard(str(board_path), board)
        (target / "edith-hdmi.kicad_pro").write_text(json.dumps(project, indent=2))
        nc = board.GetDesignSettings().m_NetSettings.GetDefaultNetclass()
        nc.SetClearance(pcb.FromMM(0.127))
        nc.SetTrackWidth(pcb.FromMM(0.15))
        nc.SetViaDiameter(pcb.FromMM(0.45))
        nc.SetViaDrill(pcb.FromMM(0.20))
        dsn = target / "edith-hdmi.dsn"
        if not pcb.ExportSpecctraDSN(board, str(dsn)):
            raise RuntimeError("Specctra export failed")
        text = dsn.read_text()
        if "(structure" not in text or "(network" not in text:
            raise RuntimeError("Incomplete Specctra export")
        if args.resume_pcb:
            text = remove_outer_dsn_planes(text)
        if (args.refine_placement or args.resume_pcb) and "(class PowerFeed " not in text:
            text = configure_power_classes(text)
        dsn.write_text(text)
        print(dsn)
    else:
        board = pcb.LoadBoard(str(board_path))
        if args.import_session:
            if not pcb.ImportSpecctraSES(board, str(args.import_session.resolve())):
                raise RuntimeError("Specctra import failed")
            pcb.SaveBoard(str(board_path), board)
            board = pcb.LoadBoard(str(board_path))
        if args.outer_ground:
            add_outer_ground(board)
            pcb.SaveBoard(str(board_path), board)
            board = pcb.LoadBoard(str(board_path))
        board.BuildConnectivity()
        pcb.ZONE_FILLER(board).Fill(board.Zones())
        pcb.SaveBoard(str(board_path), board)
        print("Copper items:", len(list(board.GetTracks())))


def add_outer_ground(board):
    existing = next(zone for zone in board.Zones() if zone.GetNetname() == "GND")
    # These connector and converter ground pads need short return paths.
    # Narrow gaps around the pins cannot accommodate multiple thermal spokes.
    solid_pads = {"J101": {"2", "23"}, "U100": {"3", "9"}, "U105": {"3", "7", "9"}}
    for foot in board.GetFootprints():
        for pad in foot.Pads():
            if pad.GetNetname() == "GND" and pad.GetNumber() in solid_pads.get(foot.GetReference(), set()):
                pad.SetLocalZoneConnection(pcb.ZONE_CONNECTION_FULL)
    occupied = {zone.GetLayer() for zone in board.Zones() if zone.GetNetname() == "GND"}
    for layer in (pcb.F_Cu, pcb.B_Cu):
        if layer in occupied:
            continue
        zone = pcb.ZONE(board)
        zone.SetLayer(layer)
        zone.SetNetCode(existing.GetNetCode())
        zone.SetLocalClearance(pcb.FromMM(0.20))
        zone.SetMinThickness(pcb.FromMM(0.20))
        zone.SetPadConnection(pcb.ZONE_CONNECTION_THERMAL)
        zone.SetThermalReliefGap(pcb.FromMM(0.22))
        zone.SetThermalReliefSpokeWidth(pcb.FromMM(0.20))
        outline = zone.Outline()
        outline.NewOutline()
        for x, y in ((125, 100.25), (189.75, 100.25), (189.75, 117.75), (125, 117.75)):
            outline.Append(pcb.FromMM(x), pcb.FromMM(y))
        outline.Outline(0).SetClosed(True)
        board.Add(zone)


if __name__ == "__main__":
    main()
