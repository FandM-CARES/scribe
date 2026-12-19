#!/usr/bin/env python3
import threading
import rclpy
import rclpy.executors
from rclpy.node import Node
from std_srvs.srv import Trigger

WAIT_TIMEOUT = 1.0


class HomeBehavior(Node):

    def __init__(self):
        super().__init__("home_behavior")
        self._home = self.create_client(Trigger, "/social_robot/home")
        self._srv = self.create_service(Trigger, "~/trigger", self._cb)
        self._home.wait_for_service(timeout_sec=WAIT_TIMEOUT)

    def _cb(self, req, res):
        threading.Thread(target=self._run, daemon=True).start()
        res.success = True
        res.message = "ok"
        return res

    def _run(self):
        self.get_logger().info("home triggered")
        self._home.call(Trigger.Request())


def main():
    rclpy.init()
    node = HomeBehavior()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass
    finally:
        if rclpy.ok():
            node.destroy_node()
            rclpy.shutdown()


if __name__ == "__main__":
    main()
