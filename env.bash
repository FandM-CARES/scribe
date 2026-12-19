#!/usr/bin/env bash
# Source this instead of install/setup.bash directly:
#   source env.bash
# It chains the ROS + workspace overlay sourcing with env vars Gazebo/Ignition
# Transport needs on machines with multiple network interfaces.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

source /opt/ros/humble/setup.bash
source "$SCRIPT_DIR/install/setup.bash"

export GZ_IP=127.0.0.1
export IGN_IP=127.0.0.1
