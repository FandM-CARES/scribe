cmake_minimum_required(VERSION 3.5)
project(nao_social)

find_package(ament_cmake REQUIRED)
find_package(ament_cmake_python REQUIRED)
find_package(social_robot_interfaces REQUIRED)

# ---- Python library package ----
ament_python_install_package(nao_control)

# ---- Install node entry points ----
# scripts/ are standalone helpers that talk to NAOqi directly through the
# `qi` Python bindings (pip install qi), not through ROS.
install(PROGRAMS
  src/nao_controller_node.py
  scripts/nao_stance.py
  scripts/disable_autonomous_life.py
  DESTINATION lib/${PROJECT_NAME}
)

# ---- Install data directories ----
install(DIRECTORY
  launch
  DESTINATION share/${PROJECT_NAME}
)

ament_package()
