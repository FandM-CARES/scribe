import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.substitutions import Command, LaunchConfiguration, PathJoinSubstitution, TextSubstitution
from launch_ros.actions import Node
from launch.launch_description_sources import PythonLaunchDescriptionSource


def generate_launch_description():
    use_sim_time = LaunchConfiguration('use_sim_time')
    world = LaunchConfiguration('world')

    pkg_ros_gz_sim = get_package_share_directory('ros_gz_sim')
    pkg_quori_urdf = get_package_share_directory('quori_urdf')
    pkg_quori_head = get_package_share_directory('quori_head_server')

    bridge_params = os.path.join(pkg_quori_urdf, 'params', 'quori_bridge.yaml')
    xacro_path = os.path.join(pkg_quori_urdf, 'urdf', 'quori_urdf.urdf.xacro')

    return LaunchDescription([
        DeclareLaunchArgument(
            'use_sim_time', default_value='true',
            description='Use simulation (Gazebo) clock if true'),
        DeclareLaunchArgument(
            'world', default_value='empty.world',
            description='World file name'),

        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(pkg_ros_gz_sim, 'launch', 'gz_sim.launch.py')),
            launch_arguments={
                'gz_args': [
                    TextSubstitution(text='-r -v 4 '),
                    PathJoinSubstitution([pkg_quori_urdf, 'worlds', world]),
                ],
                'use_sim_time': use_sim_time,
            }.items(),
        ),

        Node(
            package='robot_state_publisher',
            executable='robot_state_publisher',
            name='robot_state_publisher',
            output='screen',
            parameters=[{
                'use_sim_time': use_sim_time,
                'robot_description': Command(['xacro ', xacro_path], on_stderr='warn'),
            }],
        ),

        Node(
            package='ros_gz_sim',
            executable='create',
            name='model_spawner',
            arguments=[
                '-name', 'quori',
                '-x', '0.0', '-y', '0.0', '-z', '0.05',
                '-world', 'default',
                '-param', 'robot_description',
            ],
            output='screen',
            parameters=[{
                'use_sim_time': use_sim_time,
                'robot_description': Command(['xacro ', xacro_path], on_stderr='warn'),
            }],
        ),

        Node(
            package='ros_gz_bridge',
            executable='parameter_bridge',
            name='quori_bridge',
            arguments=['--ros-args', '-p', f'config_file:={bridge_params}'],
            output='screen',
            parameters=[{'use_sim_time': use_sim_time}],
        ),

        Node(
            package='ros_gz_image',
            executable='image_bridge',
            name='image_bridge_depth',
            arguments=['camera/depth/image_raw'],
            output='screen',
            parameters=[{'use_sim_time': use_sim_time}],
        ),

        Node(
            package='ros_gz_image',
            executable='image_bridge',
            name='image_bridge_color',
            arguments=['camera/color/image_raw'],
            output='screen',
            parameters=[{'use_sim_time': use_sim_time}],
        ),

        Node(
            package='quori_head_server',
            executable='head_action_server',
            name='head_move_action_server',
            output='screen',
            parameters=[{'use_sim_time': use_sim_time}],
        ),
    ])
