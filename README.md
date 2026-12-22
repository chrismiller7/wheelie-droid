# Wheelie Droid

A small Star Wars–style droid on four mecanum wheels. It drives in any direction and turns its head toward wherever it's going. It's controlled by a FlySky transmitter and runs on an Arduino UNO R4 Minima with an L293D motor shield.

![Wheelie Droid, front-right view](docs/images/droid_iso_front_right.png)

## Repository layout

```
wheelie droid/
├── platformio.ini        PlatformIO config (env: uno_r4_minima)
├── src/main.cpp          Firmware: iBus input, mecanum mixing, head servo
├── docs/
│   ├── wiring-diagram.svg           Wiring diagram
│   ├── images/                      Renders of the droid; images/parts/ has each printed part
│   └── parts/                       Pictures of the electronics
└── cad/
    ├── Wheelie_Droid_assembly.f3d   Full Fusion 360 assembly
    ├── f3d/                         Each component as its own Fusion file
    ├── stl/                         Each component as an STL
    └── scripts/
        ├── ExportAll/               Fusion script: re-exports STLs, f3d files and all pictures
        └── ExportPartImages/        Fusion script that saves the part pictures
```

The printed-part STLs in `cad/stl/` are already in print orientation, so they load into the slicer ready to print with no supports.

### Re-exporting after a design change

With the `droid` design open in Fusion, go to Utilities > Add-Ins > Scripts and Add-Ins, click **+** next to My Scripts, pick `cad/scripts/ExportAll`, then click Run. It rewrites:

- `cad/stl/`: the 9 printed parts, rotated into print orientation and placed on the bed
- `cad/f3d/` and `cad/Wheelie_Droid_assembly.f3d`: the printed parts and the full assembly with the REF parts
- `docs/images/droid_*.png` and `docs/images/parts/`: the overview and part pictures

It doesn't change or save the design. `docs/images/ports_labeled.png` has hand-placed labels, so the script leaves it alone.

## Parts list

### Printed parts

| Picture | Part | Qty | File | Print orientation |
|---|---|---|---|---|
| <img src="docs/images/parts/Arm_Left.png" width="140" alt="Arm Left"> | Arm Left | 1 | [`Arm_Left.stl`](cad/stl/Arm_Left.stl) | Wheel side down |
| <img src="docs/images/parts/Arm_Right.png" width="140" alt="Arm Right"> | Arm Right | 1 | [`Arm_Right.stl`](cad/stl/Arm_Right.stl) | Wheel side down |
| <img src="docs/images/parts/Rear_Leg.png" width="140" alt="Rear Leg"> | Rear Leg | 1 | [`Rear_Leg.stl`](cad/stl/Rear_Leg.stl) | Ridged cover down |
| <img src="docs/images/parts/Torso.png" width="140" alt="Torso"> | Torso | 1 | [`Torso.stl`](cad/stl/Torso.stl) | Floor down |
| <img src="docs/images/parts/Torso_Lid.png" width="140" alt="Torso Lid"> | Torso Lid | 1 | [`Torso_Lid.stl`](cad/stl/Torso_Lid.stl) | Upside down |
| <img src="docs/images/parts/Neck_Servo_Mount.png" width="140" alt="Neck Servo Mount"> | Neck Servo Mount | 1 | [`Neck_Servo_Mount.stl`](cad/stl/Neck_Servo_Mount.stl) | Flange down |
| <img src="docs/images/parts/Neck_Shell.png" width="140" alt="Neck Shell"> | Neck Shell | 1 | [`Neck_Shell.stl`](cad/stl/Neck_Shell.stl) | Bottom rim down |
| <img src="docs/images/parts/Neck_Coupler.png" width="140" alt="Neck Coupler"> | Neck Coupler | 1 | [`Neck_Coupler.stl`](cad/stl/Neck_Coupler.stl) | Flat bottom down, horn and magnet pockets up |
| <img src="docs/images/parts/Head.png" width="140" alt="Head"> | Head | 1 | [`Head.stl`](cad/stl/Head.stl) | Top down (circuit-board detail on the bed) |

### Electronics

Linked item names open an Amazon search for that part.

| Picture | Item | Qty | Notes |
|---|---|---|---|
| <img src="docs/parts/arduino-uno-r4-minima.svg" width="110" alt="Arduino UNO R4 Minima"> | [Arduino UNO R4 Minima](https://www.amazon.com/s?k=Arduino+UNO+R4+Minima) | 1 | Mounts on the standoffs in the torso floor |
| <img src="docs/parts/l293d-motor-shield.svg" width="110" alt="L293D motor shield"> | [L293D motor shield (Adafruit v1 style)](https://www.amazon.com/s?k=L293D+motor+drive+shield+Arduino) | 1 | Drives the 4 motors through ports M1–M4; head servo on SERVO_1 |
| <img src="docs/parts/tt-motor-metal.svg" width="110" alt="Metal TT gear motor"> | [Metal TT gear motor](https://www.amazon.com/s?k=metal+gear+TT+motor) | 4 | Use the screws and nuts that come with them |
| <img src="docs/parts/mecanum-wheel.svg" width="110" alt="Mecanum wheel"> | [Mecanum wheel, 66 mm (TT shaft)](https://www.amazon.com/s?k=66mm+mecanum+wheel+TT+motor) | 4 | 2 × type A, 2 × type B |
| <img src="docs/parts/mg90s-servo.svg" width="110" alt="MG90S micro servo"> | [MG90S micro servo, with double-arm horn](https://www.amazon.com/s?k=MG90S+micro+servo) | 1 | Turns the head |
| <img src="docs/parts/flysky-fs-i6-fs-ia6b.svg" width="110" alt="FlySky FS-i6 transmitter and FS-iA6B receiver"> | [FlySky transmitter and iBus receiver](https://www.amazon.com/s?k=FlySky+FS-i6+FS-iA6B) | 1 set | For example FS-i6 with FS-iA6B; the receiver's i-BUS SERVO output goes to D0 |
| <img src="docs/parts/battery-12v-2600mah.svg" width="110" alt="12 V battery and charger"> | [12 V 2600 mAh rechargeable lithium battery, with 12.6 V 1 A charger](https://www.amazon.com/s?k=12V+2600mAh+rechargeable+lithium+battery+12.6V+1A+charger) | 1 | Powers the motors (shield EXT_PWR) and the Arduino (VIN). Charge it with the included 12.6 V charger only |
| <img src="docs/parts/power-switch.svg" width="110" alt="Power switch"> | Power switch | 1 | On the battery's red (+) lead, between the battery and the shield's EXT_PWR |
| <img src="docs/parts/hookup-wire.svg" width="110" alt="Hookup wire"> | [Hookup wire](https://www.amazon.com/s?k=22+AWG+stranded+hookup+wire) | — | 20–22 AWG stranded for the motors, 18–20 AWG from the battery |
| <img src="docs/parts/ceramic-capacitor-104.svg" width="110" alt="0.1 µF ceramic capacitor"> | [0.1 µF ceramic capacitor (marked 104)](https://www.amazon.com/s?k=0.1uF+104+ceramic+capacitor) | 4 | Soldered across each motor's terminals to reduce noise |

### Hardware

All M3 screws are socket head.

| Item | Qty | Where |
|---|---|---|
| M3 × 16 + M3 nut | 4 | Arms to torso, 2 per arm (counterbored on the arm, nut on the inside) |
| M3 × 12 + M3 nut | 4 | Rear leg bridge to the torso floor (nuts glued into the torso nut wells) |
| M3 × 10 | 4 | Lid to torso, one per corner (threads into the corner blocks) |
| M3 × 10 + M3 nut | 4 | Neck servo mount flange through the lid (nuts sit in the wells under the lid) |
| M3 × 6 | 4 | Arduino to the standoffs (self-tapping into 2.6 mm pilots) |
| M2.5 × 25 | 4 | Metal TT motors |
| TT motor screws (included with the motors) | 8 | 2 per motor: front motors through the arms, rear motors through the leg into the centre rib |
| MG90S mounting screws (included with the servo) | 2 | Servo tabs to the neck servo mount ledges |
| Servo horn screw (included with the servo) | 1 | Holds the horn and the neck coupler onto the servo |
| Neodymium disc magnets, 10 mm diameter × 3 mm thick | 8 | 4 in the neck coupler, 4 in the head; glue them in, checking polarity so the head attracts |

Totals: M3 × 16 ×4, M3 × 12 ×4, M3 × 10 ×8, M3 × 6 ×4, M3 nuts ×12, M2.5 × 25 ×4.

The rear-leg centre-rib holes are 2.6 mm (sized for M3). If the smaller TT screws don't bite, put a drop of CA glue in each hole and let it set before driving them in.

## Ports

![Torso ports: Arduino USB-C through the window in the left arm, Arduino DC barrel jack on the same side wall, and the LiPo charging port on the rear torso wall](docs/images/ports_labeled.png)

- **Arduino USB-C**: through the window in the left arm, for programming.
- **Arduino DC barrel jack**: on the left torso wall, next to the arm.
- **LiPo charging port**: on the rear torso wall.

## Wiring

![Wiring diagram: Arduino UNO R4 Minima with L293D shield, four TT motors, MG90S head servo, FS-iA6B receiver and 12 V battery](docs/wiring-diagram.svg)

## Wheel orientation

![Mecanum wheel orientation seen from above: rollers form an X, type A on front left and rear right, type B on front right and rear left](docs/wheel-orientation.svg)
