cmake_minimum_required(VERSION 3.8)
project(social_robot_interfaces)

find_package(ament_cmake REQUIRED)
find_package(rosidl_default_generators REQUIRED)
find_package(rosidl_default_runtime REQUIRED)

set(srv_files
  srv/Say.srv
  srv/LookInDirection.srv
  srv/PointAt.srv
  srv/TiltHead.srv
  srv/SetEyes.srv
  srv/Pause.srv
  srv/RunBehavior.srv
  srv/SetJoint.srv
)

rosidl_generate_interfaces(${PROJECT_NAME}
  ${srv_files}
  DEPENDENCIES
)

if(BUILD_TESTING)
  find_package(ament_lint_auto REQUIRED)
  set(ament_cmake_copyright_FOUND TRUE)
  set(ament_cmake_cpplint_FOUND TRUE)
  ament_lint_auto_find_test_dependencies()
endif()

ament_package()
