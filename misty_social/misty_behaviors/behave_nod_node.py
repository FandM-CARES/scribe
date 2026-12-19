#!/usr/bin/env python3
import threading
import rclpy
import rclpy.executors
from rclpy.node import Node
from std_srvs.srv import Trigger

from social_robot_interfaces.srv import LookInDirection, Pause

WAIT_TIMEOUT = 1.0


class NodBehavior(Node):

    def __init__(self):
        super().__init__("nod_behavior")
        self._look = self.create_client(LookInDirection, "/social_robot/look")
        self._pause = self.create_client(Pause, "/social_robot/pause")
        self._srv = self.create_service(Trigger, "~/trigger", self._cb)

        self._look.wait_for_service(timeout_sec=WAIT_TIMEOUT)
        self._pause.wait_for_service(timeout_sec=WAIT_TIMEOUT)

    def _cb(self, req, res):
        threading.Thread(target=self._run, daemon=True).start()
        res.success = True
        res.message = "ok"
        return res

    def _run(self):
        self.get_logger().info("nod triggered")
        for _ in range(3):
            self._look.call(LookInDirection.Request(direction="down"))
            self._pause.call(Pause.Request(milliseconds=150))
            self._look.call(LookInDirection.Request(direction="center"))
            self._pause.call(Pause.Request(milliseconds=150))


def main():
    rclpy.init()
    node = NodBehavior()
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
