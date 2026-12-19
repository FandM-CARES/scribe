import os
import tempfile
import subprocess
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, ExecuteProcess, SetEnvironmentVariable
from launch.conditions import IfCondition, UnlessCondition
from launch.substitutions import LaunchConfiguration
from launch.launch_description_sources import PythonLaunchDescriptionSource
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():
    pkg_dir = get_package_share_directory('misty_social')
    urdf_file = os.path.join(pkg_dir, 'urdf', 'misty.urdf')
    meshes_dir = os.path.join(pkg_dir, 'meshes')

    with open(urdf_file, 'r') as f:
        urdf_content = f.read()
    urdf_content = urdf_content.replace('package://misty_social/meshes/', meshes_dir + '/')

    tmp_urdf = os.path.join(tempfile.gettempdir(), 'misty_fixed.urdf')
    with open(tmp_urdf, 'w') as f:
        f.write(urdf_content)

    # Convert URDF to SDF for Gazebo
    tmp_sdf = os.path.join(tempfile.gettempdir(), 'misty_fixed.sdf')
    try:
        result = subprocess.run(
            ['gz', 'sdf', '-p', tmp_urdf],
            capture_output=True, text=True, check=True, timeout=30,
        )
        with open(tmp_sdf, 'w') as f:
            f.write(result.stdout)
    except Exception as e:
        tmp_sdf = tmp_urdf

    gui_config = os.path.join(pkg_dir, 'config', 'misty_gui.config')

    return LaunchDescription([
        DeclareLaunchArgument('headless', default_value='false',
                              description='Run Gazebo without GUI'),

        SetEnvironmentVariable('GZ_SIM_RESOURCE_PATH', meshes_dir),
        SetEnvironmentVariable('GZ_SIM_SYSTEM_PLUGIN_PATH',
                                '/usr/lib/x86_64-linux-gnu/gz-sim-8/plugins'),

        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(get_package_share_directory('ros_gz_sim'),
                             'launch', 'gz_sim.launch.py')
            ),
            condition=IfCondition(LaunchConfiguration('headless')),
            launch_arguments={
                'gz_args': '-r -s empty.sdf',
                'gz_version': '8',
                'on_exit_shutdown': 'true',
            }.items(),
        ),

        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(get_package_share_directory('ros_gz_sim'),
                             'launch', 'gz_sim.launch.py')
            ),
            condition=UnlessCondition(LaunchConfiguration('headless')),
            launch_arguments={
                'gz_args': f'-r empty.sdf --gui-config {gui_config}',
                'gz_version': '8',
                'on_exit_shutdown': 'true',
            }.items(),
        ),

        ExecuteProcess(
            cmd=['bash', '-c',
                 f'sleep 5 && gz service -s /world/empty/create/blocking'
                 f' --reqtype gz.msgs.EntityFactory'
                 f' --reptype gz.msgs.Boolean'
                 f' --timeout 15000'
                 f' --req \'sdf_filename: "{tmp_sdf}" name: "misty"'
                 f' pose: {{position: {{z: 0.15}} orientation: {{w: 1}}}}\''],
            output='screen',
        ),
    ])
