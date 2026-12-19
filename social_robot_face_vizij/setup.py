from setuptools import find_packages, setup

package_name = "social_robot_face_vizij"

setup(
    name=package_name,
    version="0.1.0",
    packages=find_packages(),
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
        (
            "share/" + package_name + "/launch",
            ["launch/vizij_face_bridge.launch.py"],
        ),
        (
            "share/" + package_name + "/config",
            ["config/vizij_face_params.yaml"],
        ),
    ],
    install_requires=["setuptools", "websocket-client"],
    zip_safe=True,
    maintainer='Willie Wilson',
    maintainer_email='jrw@fandm.edu',
    description="Generalized Vizij face bridge for social_robot_interfaces",
    license="MIT",
    entry_points={
        "console_scripts": [
            "vizij_face_node = social_robot_face_vizij.vizij_face_node:main",
        ],
    },
)
