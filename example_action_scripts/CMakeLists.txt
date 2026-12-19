cmake_minimum_required(VERSION 3.5)
project(example_action_scripts)

find_package(ament_cmake REQUIRED)

install(DIRECTORY ./
  DESTINATION share/${PROJECT_NAME}
  FILES_MATCHING PATTERN "*.json"
)

ament_package()
