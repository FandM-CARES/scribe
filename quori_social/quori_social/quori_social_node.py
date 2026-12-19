import sys
import json
import os
import rclpy
from rclpy.node import Node
from rclpy.executors import MultiThreadedExecutor

from std_msgs.msg import String
from std_srvs.srv import Trigger

from social_robot_interfaces.srv import (
    Say, LookInDirection, PointAt, TiltHead, SetEyes, Pause, RunBehavior, SetJoint,
)

from ament_index_python.packages import PackageNotFoundError, get_package_share_directory

from .quori_robot import QuoriRobot
from .gz_quori import GazeboBackend
from .real_quori import RealQuoriBackend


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


class QuoriControllerNode(Node):

    def __init__(self):
        super().__init__("social_robot")

        backend_type = self.declare_parameter("backend", "gz").value
        face_enabled = self.declare_parameter("face_enabled", True).value
        self.get_logger().info(f"backend: {backend_type}")

        if backend_type == "real":
            ip = self.declare_parameter("quori_ip", "192.168.1.100").value
            port = self.declare_parameter("quori_port", 80).value
            self.get_logger().info(f"real Quori IP: {ip}:{port}")
            backend = RealQuoriBackend()
        elif backend_type == "print":
            from .print_quori import PrintQuoriBackend
            backend = PrintQuoriBackend()
        else:
            backend = GazeboBackend(self)

        self._robot = QuoriRobot(backend)
        self._face = face_enabled

        if self._face:
            ns = "/social_robot_face"
            self._cli_eyes = self.create_client(SetEyes, f"{ns}/set_eyes")
            self._cli_look = self.create_client(LookInDirection, f"{ns}/look")
            self._cli_tilt = self.create_client(TiltHead, f"{ns}/tilt")
            self._cli_say = self.create_client(Say, f"{ns}/say")
            self._cli_home = self.create_client(Trigger, f"{ns}/home")
            self._cli_set_joint = self.create_client(SetJoint, f"{ns}/set_joint")
            self.get_logger().info("face bridge clients created")

        self.create_service(Say, "~/say", self._cb_say)
        self.create_service(LookInDirection, "~/look", self._cb_look)
        self.create_service(PointAt, "~/point", self._cb_point)
        self.create_service(TiltHead, "~/tilt", self._cb_tilt)
        self.create_service(SetEyes, "~/set_eyes", self._cb_eyes)
        self.create_service(Pause, "~/pause", self._cb_pause)
        self.create_service(Trigger, "~/home", self._cb_home)
        self.create_service(SetJoint, "~/set_joint", self._cb_set_joint)
        self.create_service(RunBehavior, "~/run_behavior", self._cb_behavior)

        self.create_subscription(String, "~/trigger", self._cb_trigger, 10)

        self.get_logger().info("Quori controller ready")

    def _forward_to_face(self, client, request):
        if not self._face:
            return
        # 0.1s was too tight for ROS2 service discovery, especially right
        # after a controller restart -- confirmed on hardware/sim as
        # silently dropping every face forward with no error at all.
        if not client.wait_for_service(timeout_sec=2.0):
            self.get_logger().warn(
                f"face bridge service {client.srv_name} not available, "
                f"forward dropped")
            return
        client.call_async(request)

    def _cb_say(self, req, res):
        self._robot.say_text(req.text)
        self._forward_to_face(self._cli_say, req)
        res.success = True; res.message = "ok"; return res

    def _cb_look(self, req, res):
        self._robot.look_in_direction(req.direction)
        self._forward_to_face(self._cli_look, req)
        res.success = True; res.message = "ok"; return res

    def _cb_point(self, req, res):
        self._robot.point_at(req.direction, req.arm)
        res.success = True; res.message = "ok"; return res

    def _cb_tilt(self, req, res):
        self._robot.tilt_head(req.direction, req.amount)
        self._forward_to_face(self._cli_tilt, req)
        res.success = True; res.message = "ok"; return res

    def _cb_eyes(self, req, res):
        self._robot.set_eyes(req.emotion)
        self._forward_to_face(self._cli_eyes, req)
        res.success = True; res.message = "ok"; return res

    def _cb_pause(self, req, res):
        self._robot.pause(req.milliseconds)
        res.success = True; res.message = "ok"; return res

    def _cb_home(self, req, res):
        self._robot.home()
        if self._face:
            req = Trigger.Request()
            self._forward_to_face(self._cli_home, req)
        res.success = True; res.message = "ok"; return res

    def _cb_set_joint(self, req, res):
        self._robot._b.set_joint(req.joint, req.position)
        self._forward_to_face(self._cli_set_joint, req)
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

    def _run_behavior_safe(self, name):
        try:
            return self._run_behavior(name)
        except Exception:
            self.get_logger().error(f"behavior {name} crashed", exc_info=True)
            print(f"[controller] FATAL: behavior {name} crashed", file=sys.stderr)
            return False

    def _run_behavior(self, name):
        name = name.lower()
        print(f"[controller] behavior: {name}", file=sys.stderr)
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

        print(f"[controller] behavior {name} done", file=sys.stderr)
        self.get_logger().info(f"behavior {name} done")
        return True


def main(args=None):
    rclpy.init(args=args)
    node = QuoriControllerNode()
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
