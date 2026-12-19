# Misty II meshes

The Misty II meshes are not included in this repository: they are derived
from Misty Robotics' CAD files, whose license does not permit
redistribution. They are only needed for simulation and RViz. Driving the
real robot (`backend:=real`) works without them.

To simulate Misty, place these STL files (in millimetres) in this folder,
then rebuild (`colcon build`):

```
BASE_FRONT_GRILL_1.stl     FRONT_LEFT_WHEEL_1.stl    MIDDLE_RIGHT_WHEEL_1.stl
BASE_LEFT_COVER_1.stl      FRONT_RIGHT_WHEEL_1.stl   NECK_GLOBE_BASE_1.stl
BASE_RIGHT_COVER_1.stl     HEAD_1.stl                REAR_LEFT_WHEEL_1.stl
base_link.stl              HEAD_VENT_LEFT_1.stl      REAR_RIGHT_WHEEL_1.stl
Battery_1.stl              HEAD_VENT_RIGHT_1.stl     RIGHT_ARM_1.stl
BODY_BASE_CONNECTOR_1.stl  LEFT_ARM_1.stl            RIGHT_ARM_CONNECTOR_1.stl
DRIVE_TRACK.stl            LEFT_ARM_CONNECTOR_1.stl  Torso_1.stl
DRIVE_TRACK_LEFT_1.stl     MIDDLE_LEFT_WHEEL_1.stl   VISOR_GLASS_1.stl
DRIVE_TRACK_RIGHT_1.stl    EYE_LENS_1.stl            FACE_1.stl
```

The source CAD (STEP, Fusion 360 and SolidWorks files) is available from
[MistyCommunity/Misty_II_CAD](https://github.com/MistyCommunity/Misty_II_CAD)
under Misty Robotics' license. The STLs above were exported from that CAD
as a Fusion 360 assembly, one STL per URDF link; `../urdf/misty.urdf` gives
each link's frame.
