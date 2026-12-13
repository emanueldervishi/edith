// EDITH prototype fit model. All dimensions in millimetres.
// Choose assembly, frame, right_arm, left_arm, right_lid or left_lid.
part = "assembly";
$fn = 42;
frame_width = 146;
arm_length = 129;
pcb = [90,18,0.8];
wall = 1.4;
side_clearance = 0.55;
tray_width = pcb.y + 2*(wall+side_clearance);
tray_height = 9;
tray_start = 5;
tray_length = 108;
lid_gap = 0.3;
// Placeholder dimensions. Replace with caliper measurements.
driver = [31,10,4];
battery = [48,15,4.5];
speaker = [14,9,3.5];
camera = [10,8,5];

module rounded_rect(w,h,r) {
    offset(r=r) square([w-2*r,h-2*r],center=true);
}

module rounded_box(size, radius=2) {
    linear_extrude(size.z) rounded_rect(size.x,size.y,radius);
}

module lens_profile() {
    hull() {
        translate([-19,3]) circle(9);
        translate([18,4]) circle(11);
        translate([-13,-9]) circle(7);
        translate([15,-9]) circle(8);
    }
}

module rims() {
    rotate([90,0,0]) linear_extrude(4,center=true)
        union() {
            for (x=[-34,34]) translate([x,0])
                difference() {
                    offset(r=2.6) lens_profile();
                    lens_profile();
                }
            hull() for (x=[-9,9]) translate([x,8]) circle(2.5);
            for (x=[-1,1]) translate([x*66,7]) rounded_rect(14,10,2.4);
        }
}

module camera_housing() {
    difference() {
        translate([0,0,16]) rounded_box([camera.x+4,camera.y+2,7]);
        translate([0,0,18]) rounded_box([camera.x,camera.y,6],1);
        translate([0,0,19.5]) rotate([90,0,0]) cylinder(h=20,d=5,center=true);
    }
}

module frame() {
    rims();
    translate([0,0,9]) rounded_box([10,3.6,9],1.4);
    camera_housing();
}

module tray_shell() {
    translate([0,tray_start+tray_length/2,0])
        rounded_box([tray_width,tray_length,tray_height],3);
    // Taper into the ear piece.
    hull() {
        translate([0,tray_start+tray_length-2,0]) rounded_box([tray_width,6,5],2.8);
        translate([0,arm_length-3,-5]) rounded_box([9,5,4],2);
    }
    translate([0,3,2]) rounded_box([10,10,6],2);
}

module arm(right=true) {
    union() {
        difference() {
            tray_shell();
            translate([0,tray_start+tray_length/2,wall])
                rounded_box([tray_width-2*wall,tray_length-2*wall,tray_height],1.6);
            // Cable feed through the hinge end.
            translate([-5,tray_start-4,3]) cube([10,7,4]);
            if (right) {
                // Openings are placed provisionally. Shift to final board datums.
                translate([-tray_width/2-1,26,3.4]) cube([4,7,3.3]);
                translate([-tray_width/2-1,91,3.4]) cube([4,4,2.5]);
            } else {
                for (i=[0:4]) translate([tray_width/2,74+i*2,4.5])
                    rotate([0,90,0]) cylinder(h=4,d=1.2,center=true);
            }
        }
        // Supports under the PCB or a foam-backed battery cradle.
        for (x=[-7.7,7.7],y=[13,53,100])
            translate([x,y,wall]) cylinder(d=1.8,h=1.2);
    }
}

module lid() {
    translate([0,tray_start+tray_length/2,tray_height]) {
        rounded_box([tray_width,tray_length,1.3],3);
        translate([0,0,-0.8])
            difference() {
                rounded_box([tray_width-2*wall-2*lid_gap,tray_length-2*wall-2*lid_gap,0.9],1.25);
                translate([0,0,-0.1])
                    rounded_box([tray_width-2*wall-2*lid_gap-1.6,tray_length-2*wall-2*lid_gap-1.6,1.2],0.7);
            }
    }
}

module equipment(right) {
    if (right) {
        color("seagreen") translate([0,56,2.6]) rounded_box([pcb.y,pcb.x,pcb.z],0.8);
        color("silver") translate([0,91,3.4]) rounded_box([15.4,15.4,2.4],0.6);
    } else {
        color("darkorange") translate([0,36,2.6]) rounded_box([battery.y,battery.x,battery.z],1.4);
        color("seagreen") translate([0,81,2.6]) rounded_box([driver.y,driver.x,driver.z],0.8);
        color("dimgray") translate([0,104,2.6]) rounded_box([speaker.y,speaker.x,speaker.z],1);
    }
}

assert(pcb.x+2*side_clearance < tray_length-2*wall);
assert(pcb.y+2*side_clearance <= tray_width-2*wall+0.001);
assert(wall+1.2+pcb.z+2.4 < tray_height-0.8);

if (part=="assembly") {
    color("#22272f") frame();
    for (s=[-1,1])
        translate([s*(frame_width/2-6),3,4]) {
            color("#22272f") arm(s==1);
            equipment(s==1);
            translate([0,0,12]) color("#395268",0.65) lid();
        }
} else if (part=="frame") frame();
else if (part=="right_arm") arm(true);
else if (part=="left_arm") arm(false);
else if (part=="right_lid" || part=="left_lid") translate([0,0,0.8-tray_height]) lid();
else assert(false, str("Unknown part: ",part));
