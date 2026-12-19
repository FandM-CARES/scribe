from setuptools import find_packages, setup

package_name = 'social_robot_script_processor'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Willie Wilson',
    maintainer_email='jrw@fandm.edu',
    description='Social robot CLI and script processor for ROS2 service calls',
    license='MIT',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'script_processor = social_robot_script_processor.script_processor:main',
            'run_action = social_robot_script_processor.script_processor:run_action_main',
            'script_listener = social_robot_script_processor.script_processor:listener_main',
            'social_robot = social_robot_script_processor.cli:main',
        ],
    },
)
