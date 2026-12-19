#!/usr/bin/env python3
import threading
import rclpy
import rclpy.executors
from rclpy.node import Node
from std_srvs.srv import Trigger

from social_robot_interfaces.srv import Say, PointAt, LookInDirection, Pause

WAIT_TIMEOUT = 1.0


class IntroduceBehavior(Node):

    def __init__(self):
        super().__init__("introduce_behavior")
        self._say = self.create_client(Say, "/social_robot/say")
        self._point = self.create_client(PointAt, "/social_robot/point")
        self._look = self.create_client(LookInDirection, "/social_robot/look")
        self._pause = self.create_client(Pause, "/social_robot/pause")
        self._srv = self.create_service(Trigger, "~/trigger", self._cb)

        self._say.wait_for_service(timeout_sec=WAIT_TIMEOUT)
        self._point.wait_for_service(timeout_sec=WAIT_TIMEOUT)
        self._look.wait_for_service(timeout_sec=WAIT_TIMEOUT)
        self._pause.wait_for_service(timeout_sec=WAIT_TIMEOUT)

    def _cb(self, req, res):
        threading.Thread(target=self._run, daemon=True).start()
        res.success = True
        res.message = "ok"
        return res

    def _run(self):
        self.get_logger().info("introduce triggered")
        self._look.call(LookInDirection.Request(direction="center"))
        self._say.call(Say.Request(text="Hello, my name is Misty."))
        self._pause.call(Pause.Request(milliseconds=500))
        self._point.call(PointAt.Request(direction="default", arm="right"))


def main():
    rclpy.init()
    node = IntroduceBehavior()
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
