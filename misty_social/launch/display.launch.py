import os
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():
    pkg_dir = get_package_share_directory('misty_social')
    urdf_path = os.path.join(pkg_dir, 'urdf', 'misty.urdf')
    rviz_config = os.path.join(pkg_dir, 'config', 'display.rviz')

    with open(urdf_path, 'r') as f:
        robot_desc = f.read()

    return LaunchDescription([
        DeclareLaunchArgument(
            'model',
            default_value=urdf_path,
            description='Path to robot URDF file'
        ),
        DeclareLaunchArgument(
            'rvizconfig',
            default_value=rviz_config,
            description='RViz config file'
        ),
        Node(
            package='robot_state_publisher',
            executable='robot_state_publisher',
            output='screen',
            parameters=[{
                'robot_description': robot_desc,
                'resource_packages': ['misty_social'],
            }]
        ),
        Node(
            package='joint_state_publisher',
            executable='joint_state_publisher',
            name='joint_state_publisher',
            output='screen'
        ),
        Node(
            package='rviz2',
            executable='rviz2',
            name='rviz2',
            arguments=['-d', LaunchConfiguration('rvizconfig')],
            output='screen'
        ),
    ])
