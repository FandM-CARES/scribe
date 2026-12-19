import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.substitutions import LaunchConfiguration
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node


def generate_launch_description():
    use_sim_time = LaunchConfiguration('use_sim_time', default='true')

    pkg_quori_social = get_package_share_directory('quori_social')
    pkg_quori_head = get_package_share_directory('quori_head_server')

    return LaunchDescription([
        DeclareLaunchArgument('use_sim_time', default_value='true'),

        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(pkg_quori_social, 'launch', 'quori_social_launch.py')),
        ),

        Node(
            package='quori_head_server',
            executable='head_action_server',
            name='head_move_action_server',
            output='screen',
            parameters=[{'use_sim_time': use_sim_time}],
        ),
    ])
