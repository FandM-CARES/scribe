from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        Node(
            package='quori_head_server',
            executable='head_action_server',
            name='head_move_action_server',
            output='screen',
        ),
    ])
