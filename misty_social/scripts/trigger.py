#!/usr/bin/env python3
"""Trigger a Misty behavior via the controller service.
Usage: ros2 run misty_social trigger.py <behavior>
"""
import sys
import time
import rclpy
from rclpy.node import Node
from social_robot_interfaces.srv import RunBehavior


def main():
    if len(sys.argv) < 2:
        print("Usage: trigger.py <behavior>", file=sys.stderr)
        sys.exit(1)

    name = sys.argv[1]
    rclpy.init()
    node = Node("misty_trigger")
    cli = node.create_client(RunBehavior, "/social_robot/run_behavior")

    if not cli.wait_for_service(timeout_sec=3.0):
        print("ERROR: /social_robot/run_behavior not found after 3s", file=sys.stderr)
        print("  Is the robot controller node running?", file=sys.stderr)
        rclpy.shutdown()
        sys.exit(1)

    req = RunBehavior.Request()
    req.name = name
    future = cli.call_async(req)
    rclpy.spin_until_future_complete(node, future, timeout_sec=5.0)

    if future.result() is not None:
        print(f"Triggered {name}: {future.result().message}")
    else:
        print(f"Failed: {future.exception()}", file=sys.stderr)
        rclpy.shutdown()
        sys.exit(1)

    node.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
