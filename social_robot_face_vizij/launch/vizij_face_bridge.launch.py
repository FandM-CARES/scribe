import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    pkg = get_package_share_directory("social_robot_face_vizij")

    return LaunchDescription([
        DeclareLaunchArgument("ws_uri", default_value="ws://127.0.0.1:9000"),
        DeclareLaunchArgument("emotion_config", default_value=""),
        DeclareLaunchArgument("use_sim_time", default_value="true"),

        Node(
            package="social_robot_face_vizij",
            executable="vizij_face_node",
            name="social_robot_face",
            output="screen",
            parameters=[{
                "ws_uri": LaunchConfiguration("ws_uri"),
                "emotion_config": LaunchConfiguration("emotion_config"),
                "use_sim_time": LaunchConfiguration("use_sim_time"),
            }],
        ),
    ])
