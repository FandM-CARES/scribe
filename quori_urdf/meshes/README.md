# Quori meshes

The Quori v2 CAD meshes are not included in this repository. Copy them from
the upstream [Quori-Robot/quori2_ros](https://github.com/Quori-Robot/quori2_ros)
repository into this folder, so it contains `DAE/`, `STP/` and `rplidar.dae`:

```bash
git clone https://github.com/Quori-Robot/quori2_ros.git /tmp/quori2_ros
cp -r /tmp/quori2_ros/quori_description/meshes/DAE \
      /tmp/quori2_ros/quori_description/meshes/STP \
      /tmp/quori2_ros/quori_description/meshes/rplidar.dae \
      quori_urdf/meshes/
```

Then rebuild (`colcon build`) so the meshes are installed.
