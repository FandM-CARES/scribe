#!/usr/bin/env python3
import json
import os
import sys
import rclpy
from rclpy.node import Node
from rclpy.executors import MultiThreadedExecutor

from std_msgs.msg import String
from std_srvs.srv import Trigger

from social_robot_interfaces.srv import (
    Say, LookInDirection, PointAt, TiltHead, SetEyes, Pause, RunBehavior,
)

from ament_index_python.packages import PackageNotFoundError, get_package_share_directory

from nao_control.nao_robot import NaoRobot
from nao_control.print_nao import PrintNaoBackend



def find_behavior_script(name):
    """Path to <name>.json, or None if there isn't one.

    Searches $BEHAVIOR_DIR, the legacy ~/ros2_ws/src/action_scripts, then the
    installed example_action_scripts package.
    """
    if not name or os.path.basename(name) != name:
        return None
    dirs = [os.environ.get("BEHAVIOR_DIR"),
            os.path.expanduser("~/ros2_ws/src/action_scripts")]
    try:
        dirs.append(get_package_share_directory("example_action_scripts"))
    except PackageNotFoundError:
        pass
    for d in dirs:
        if d:
            path = os.path.join(d, f"{name}.json")
            if os.path.isfile(path):
                return path
    return None

# No SetJoint service, on purpose: raw joint commands to the real robot only
# go through NaoRobot's direction- and emotion-based actions.


class NaoControllerNode(Node):

    def __init__(self):
        super().__init__("social_robot")

        backend_type = self.declare_parameter("backend", "print").value
        self.get_logger().info(f"backend: {backend_type}")

        if backend_type == "real":
            from nao_control.real_nao import RealNaoBackend
            ip = self.declare_parameter("nao_ip", "").value
            port = self.declare_parameter("nao_port", 9559).value
            if not ip:
                raise ValueError("backend:=real requires nao_ip to be set")
            self.get_logger().info(f"real NAO IP: {ip}:{port}")
            backend = RealNaoBackend(self, ip, port)
        else:
            backend = PrintNaoBackend()

        self._robot = NaoRobot(backend)

        self.create_service(Say, "~/say", self._cb_say)
        self.create_service(LookInDirection, "~/look", self._cb_look)
        self.create_service(PointAt, "~/point", self._cb_point)
        self.create_service(TiltHead, "~/tilt", self._cb_tilt)
        self.create_service(SetEyes, "~/set_eyes", self._cb_eyes)
        self.create_service(Pause, "~/pause", self._cb_pause)
        self.create_service(Trigger, "~/home", self._cb_home)
        self.create_service(RunBehavior, "~/run_behavior", self._cb_behavior)

        self.create_subscription(String, "~/trigger", self._cb_trigger, 10)

        self.get_logger().info("NAO controller ready")

    # ---- atomic service callbacks ----

    def _cb_say(self, req, res):
        self._robot.say_text(req.text)
        res.success = True; res.message = "ok"; return res

    def _cb_look(self, req, res):
        self._robot.look_in_direction(req.direction)
        res.success = True; res.message = "ok"; return res

    def _cb_point(self, req, res):
        self._robot.point_at(req.direction, req.arm)
        res.success = True; res.message = "ok"; return res

    def _cb_tilt(self, req, res):
        self._robot.tilt_head(req.direction, req.amount)
        res.success = True; res.message = "ok"; return res

    def _cb_eyes(self, req, res):
        self._robot.set_eyes(req.emotion)
        res.success = True; res.message = "ok"; return res

    def _cb_pause(self, req, res):
        self._robot.pause(req.milliseconds)
        res.success = True; res.message = "ok"; return res

    def _cb_home(self, req, res):
        self._robot.home()
        res.success = True; res.message = "ok"; return res

    def _cb_trigger(self, msg: String):
        name = msg.data.strip()
        if name:
            self._run_behavior_safe(name)

    def _cb_behavior(self, req, res):
        name = req.name
        ok = self._run_behavior_safe(name)
        res.success = ok
        res.message = f"completed {name}" if ok else f"behavior not found or failed: {name}"
        return res

    # ---- behaviors loaded from JSON files ----

    def _run_behavior_safe(self, name):
        try:
            return self._run_behavior(name)
        except Exception:
            self.get_logger().error(f"behavior {name} crashed", exc_info=True)
            print(f"[controller] FATAL: behavior {name} crashed", file=sys.stderr)
            return False

    def _run_behavior(self, name):
        name = name.lower()
        self.get_logger().info(f"behavior: {name}")

        path = find_behavior_script(name)
        if path is None:
            self.get_logger().warn(f"unknown behavior: {name}")
            return False

        with open(path) as f:
            data = json.load(f)

        actions = data.get("actionList", [])
        if actions:
            self._robot.run_script(actions)

        self.get_logger().info(f"behavior {name} done")
        return True


def main(args=None):
    rclpy.init(args=args)
    node = None
    try:
        node = NaoControllerNode()
    except Exception:
        print("[controller] FATAL: failed to start NaoControllerNode", file=sys.stderr)
        raise
    finally:
        if node is None and rclpy.ok():
            rclpy.shutdown()

    executor = MultiThreadedExecutor(num_threads=8)
    executor.add_node(node)
    try:
        executor.spin()
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass
    finally:
        executor.remove_node(node)
        if rclpy.ok():
            node.destroy_node()
            rclpy.shutdown()


if __name__ == "__main__":
    main()
