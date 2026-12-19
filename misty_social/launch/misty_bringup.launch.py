import os
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration, PythonExpression
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():
    pkg_dir = get_package_share_directory("misty_social")

    return LaunchDescription([
        DeclareLaunchArgument(
            "backend", default_value="gz",
            description="Robot backend: gz (Gazebo) or real (physical Misty)"
        ),
        DeclareLaunchArgument(
            "misty_ip", default_value="192.168.1.100",
            description="IP address of the real Misty robot"
        ),
        DeclareLaunchArgument(
            "misty_port", default_value="80",
            description="Port of the real Misty robot"
        ),
        # ---- Misty controller node (always runs) ----
        Node(
            package="misty_social",
            executable="misty_controller_node.py",
            name="social_robot",
            output="screen",
            parameters=[{
                "backend": LaunchConfiguration("backend"),
                "misty_ip": LaunchConfiguration("misty_ip"),
                "misty_port": LaunchConfiguration("misty_port"),
                "face_enabled": PythonExpression(["'", LaunchConfiguration("backend"), "' == 'gz'"]),
            }],
        ),

        # ---- Vizij face bridge (only when backend=gz) ----
        Node(
            package="social_robot_face_vizij",
            executable="vizij_face_node",
            name="social_robot_face",
            output="screen",
            condition=IfCondition(PythonExpression(["'", LaunchConfiguration("backend"), "' == 'gz'"])),
            parameters=[{
                "use_sim_time": True,
            }],
        ),

        # ---- Gazebo + spawn (only when backend=gz) ----
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(pkg_dir, "launch", "gazebo.launch.py")
            ),
            condition=IfCondition(PythonExpression(["'", LaunchConfiguration("backend"), "' == 'gz'"])),
        ),

    ])
