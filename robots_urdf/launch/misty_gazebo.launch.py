import os
from launch import LaunchDescription
from launch.actions import ExecuteProcess, SetEnvironmentVariable
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():
    pkg_dir = get_package_share_directory('robots_urdf')
    urdf_path = os.path.join(pkg_dir, 'urdf', 'misty', 'misty.urdf')
    relay_path = os.path.join(pkg_dir, 'launch', 'joint_state_relay.py')
    models_dir = os.path.join(pkg_dir, 'models')

    with open(urdf_path) as f:
        robot_desc = f.read()

    world_path = os.path.join(pkg_dir, 'worlds', 'misty.world')

    return LaunchDescription([
        SetEnvironmentVariable('GZ_SIM_RESOURCE_PATH', models_dir),
        ExecuteProcess(
            cmd=['gz', 'sim', '-r', world_path],
            output='screen',
        ),
        Node(
            package='robot_state_publisher',
            executable='robot_state_publisher',
            output='screen',
            parameters=[{'robot_description': robot_desc}]
        ),
        Node(
            package='joint_state_publisher_gui',
            executable='joint_state_publisher_gui',
            output='screen',
        ),
        ExecuteProcess(
            cmd=['python3', relay_path],
            output='screen',
        ),
    ])
