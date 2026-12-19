from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument(
            "backend", default_value="print",
            description="Robot backend: print (dry-run, logs actions, no "
                        "hardware needed) or real (physical NAO via "
                        "naoqi_driver2)"
        ),
        DeclareLaunchArgument(
            "nao_ip", default_value="",
            description="IP address of the real NAO robot (required when "
                        "backend:=real)"
        ),
        DeclareLaunchArgument(
            "nao_port", default_value="9559",
            description="NAOqi port on the real NAO robot"
        ),
        Node(
            package="nao_social",
            executable="nao_controller_node.py",
            name="social_robot",
            output="screen",
            parameters=[{
                "backend": LaunchConfiguration("backend"),
                "nao_ip": LaunchConfiguration("nao_ip"),
                "nao_port": LaunchConfiguration("nao_port"),
            }],
        ),
    ])
