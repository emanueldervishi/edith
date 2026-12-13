# EDITH glasses fit model

Open [edith.scad](edith.scad) in OpenSCAD. The assembly shows the frame, camera pod, two open electronics trays and their removable lids. The right tray allocates room for the controller and antenna lead. The left tray has provisional battery, Sony driver and speaker envelopes. The view places the lids above the arms so the cavity can be inspected.

![EDITH frame with open electronics trays](assembly-preview.png)

The current CAD uses a 90 × 18 × 0.8 mm controller envelope. The outside tray width is 21.9 mm. Those dimensions make this a custom frame prototype. Driver, lenses, battery, camera and speaker sizes are placeholders, and the hinge interface, nose fit, acoustic seal and fasteners need a physical fit pass.

Set `part` to `frame`, `right_arm`, `left_arm`, `right_lid`, or `left_lid`. Render with F6 and export a separate STL for a dummy fit print. Lightly secure the lids for the fit check. Design final retention after verifying cable exits, flex strain relief, microphone port clearance, charge access, antenna clearance and eye alignment.
