cmake_minimum_required(VERSION 3.5)
project(misty_social)

find_package(ament_cmake REQUIRED)
find_package(ament_cmake_python REQUIRED)
find_package(social_robot_interfaces REQUIRED)

# ---- Python library package ----
ament_python_install_package(misty_control)

# ---- Install node entry points ----
install(PROGRAMS
  src/misty_controller_node.py
  scripts/trigger.py
  DESTINATION lib/${PROJECT_NAME}
)

# ---- Install data directories ----
install(DIRECTORY
  meshes
  urdf
  launch
  config
  worlds
  DESTINATION share/${PROJECT_NAME}
)

ament_package()
