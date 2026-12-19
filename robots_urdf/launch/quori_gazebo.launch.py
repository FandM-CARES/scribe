import os
import tempfile
import subprocess
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():
    pkg_dir = get_package_share_directory('robots_urdf')
    urdf_path = os.path.join(pkg_dir, 'urdf', 'quori', 'quori.urdf')

    # Convert URDF to SDF, then fix mesh paths to absolute URIs
    quori_desc_share = get_package_share_directory('quori_description')

    result = subprocess.run(
        ['gz', 'sdf', '-p', urdf_path],
        capture_output=True, text=True, check=True, timeout=30,
    )
    sdf_content = result.stdout

    # gz sdf -p converts package:// to model:// URIs. At runtime Gazebo
    # resolves model:// through GZ_SIM_RESOURCE_PATH but may not find
    # ROS packages there. Replace with the absolute install path.
    sdf_content = sdf_content.replace(
        'model://quori_description',
        quori_desc_share,
    )

    spawn_height = 0.1
    world_path = os.path.join(tempfile.gettempdir(), 'quori_world.sdf')

    world_sdf = f'''<?xml version="1.0"?>
<sdf version="1.11">
  <world name="default">
    <physics name="1ms" type="ode">
      <max_step_size>0.001</max_step_size>
      <real_time_factor>1.0</real_time_factor>
    </physics>
    <plugin filename="gz-sim-physics-system" name="gz::sim::systems::Physics"/>
    <plugin filename="gz-sim-user-commands-system" name="gz::sim::systems::UserCommands"/>
    <plugin filename="gz-sim-scene-broadcaster-system" name="gz::sim::systems::SceneBroadcaster"/>
    <plugin filename="gz-sim-contact-system" name="gz::sim::systems::Contact"/>

    <light type="directional" name="sun">
      <cast_shadows>true</cast_shadows>
      <pose>0 0 10 0 0 0</pose>
      <diffuse>0.8 0.8 0.8 1</diffuse>
      <specular>0.2 0.2 0.2 1</specular>
      <attenuation><range>1000</range><constant>0.9</constant><linear>0.01</linear><quadratic>0.001</quadratic></attenuation>
      <direction>-0.5 0.1 -0.9</direction>
    </light>

    <model name="ground_plane">
      <static>true</static>
      <link name="link">
        <collision name="collision">
          <geometry>
            <plane><normal>0 0 1</normal><size>100 100</size></plane>
          </geometry>
        </collision>
        <visual name="visual">
          <geometry>
            <plane><normal>0 0 1</normal><size>100 100</size></plane>
          </geometry>
          <material>
            <ambient>0.8 0.8 0.8 1</ambient>
            <diffuse>0.8 0.8 0.8 1</diffuse>
            <specular>0.8 0.8 0.8 1</specular>
          </material>
        </visual>
      </link>
    </model>

    <include>
      <uri>file://{tempfile.gettempdir()}/quori_model.sdf</uri>
      <name>quori</name>
      <pose>0 0 {spawn_height} 0 0 0</pose>
    </include>
  </world>
</sdf>'''

    with open(world_path, 'w') as f:
        f.write(world_sdf)

    model_path = os.path.join(tempfile.gettempdir(), 'quori_model.sdf')
    with open(model_path, 'w') as f:
        f.write(sdf_content)

    gazebo_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(get_package_share_directory('ros_gz_sim'),
                         'launch', 'gz_sim.launch.py')
        ),
        launch_arguments={
            'gz_args': f'-r {world_path}',
            'gz_version': '8',
            'on_exit_shutdown': 'true',
        }.items(),
    )

    with open(urdf_path) as f:
        urdf_content = f.read()

    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        output='screen',
        parameters=[{'robot_description': urdf_content}],
    )

    return LaunchDescription([
        robot_state_publisher,
        gazebo_launch,
    ])
