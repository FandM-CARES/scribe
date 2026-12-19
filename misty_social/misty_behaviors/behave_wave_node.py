#!/usr/bin/env python3
import threading
import rclpy
import rclpy.executors
from rclpy.node import Node
from std_srvs.srv import Trigger

from social_robot_interfaces.srv import PointAt, SetEyes, Pause

WAIT_TIMEOUT = 1.0


class WaveBehavior(Node):

    def __init__(self):
        super().__init__("wave_behavior")
        self._point = self.create_client(PointAt, "/social_robot/point")
        self._eyes = self.create_client(SetEyes, "/social_robot/set_eyes")
        self._pause = self.create_client(Pause, "/social_robot/pause")
        self._srv = self.create_service(Trigger, "~/trigger", self._cb)

        self._eyes.wait_for_service(timeout_sec=WAIT_TIMEOUT)
        self._point.wait_for_service(timeout_sec=WAIT_TIMEOUT)
        self._pause.wait_for_service(timeout_sec=WAIT_TIMEOUT)

    def _cb(self, req, res):
        threading.Thread(target=self._run, daemon=True).start()
        res.success = True
        res.message = "ok"
        return res

    def _run(self):
        self.get_logger().info("wave triggered")
        self._eyes.call(SetEyes.Request(emotion="happy"))
        for _ in range(3):
            self._point.call(PointAt.Request(direction="upwards", arm="right"))
            self._pause.call(Pause.Request(milliseconds=200))
            self._point.call(PointAt.Request(direction="forwards", arm="right"))
            self._pause.call(Pause.Request(milliseconds=200))
        self._point.call(PointAt.Request(direction="default", arm="right"))


def main():
    rclpy.init()
    node = WaveBehavior()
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
