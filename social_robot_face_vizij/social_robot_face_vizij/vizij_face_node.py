import json
import os
import threading
import time
import rclpy
from rclpy.node import Node
from rclpy.executors import MultiThreadedExecutor
from ament_index_python.packages import PackageNotFoundError, get_package_share_directory
from std_msgs.msg import String
from std_srvs.srv import Trigger
from social_robot_interfaces.srv import (
    Say, LookInDirection, PointAt, TiltHead, SetEyes, Pause, SetJoint, RunBehavior,
)

from .vizij_ws_client import VizijWsClient
from .emotion_mapper import EmotionMapper


GAZE_MAP = {
    "center":     {"standard/left_eye/pos/x": {"f64": 0.0}, "standard/left_eye/pos/y": {"f64": 0.0}, "standard/right_eye/pos/x": {"f64": 0.0}, "standard/right_eye/pos/y": {"f64": 0.0}},
    "up":         {"standard/left_eye/pos/x": {"f64": 0.0}, "standard/left_eye/pos/y": {"f64": 0.8}, "standard/right_eye/pos/x": {"f64": 0.0}, "standard/right_eye/pos/y": {"f64": 0.8}},
    "down":       {"standard/left_eye/pos/x": {"f64": 0.0}, "standard/left_eye/pos/y": {"f64": -0.8}, "standard/right_eye/pos/x": {"f64": 0.0}, "standard/right_eye/pos/y": {"f64": -0.8}},
    "left":       {"standard/left_eye/pos/x": {"f64": -0.8}, "standard/left_eye/pos/y": {"f64": 0.0}, "standard/right_eye/pos/x": {"f64": -0.8}, "standard/right_eye/pos/y": {"f64": 0.0}},
    "right":      {"standard/left_eye/pos/x": {"f64": 0.8}, "standard/left_eye/pos/y": {"f64": 0.0}, "standard/right_eye/pos/x": {"f64": 0.8}, "standard/right_eye/pos/y": {"f64": 0.0}},
    "upperleft":  {"standard/left_eye/pos/x": {"f64": -0.6}, "standard/left_eye/pos/y": {"f64": 0.6}, "standard/right_eye/pos/x": {"f64": -0.6}, "standard/right_eye/pos/y": {"f64": 0.6}},
    "upperright": {"standard/left_eye/pos/x": {"f64": 0.6}, "standard/left_eye/pos/y": {"f64": 0.6}, "standard/right_eye/pos/x": {"f64": 0.6}, "standard/right_eye/pos/y": {"f64": 0.6}},
    "lowerleft":  {"standard/left_eye/pos/x": {"f64": -0.6}, "standard/left_eye/pos/y": {"f64": -0.6}, "standard/right_eye/pos/x": {"f64": -0.6}, "standard/right_eye/pos/y": {"f64": -0.6}},
    "lowerright": {"standard/left_eye/pos/x": {"f64": 0.6}, "standard/left_eye/pos/y": {"f64": -0.6}, "standard/right_eye/pos/x": {"f64": 0.6}, "standard/right_eye/pos/y": {"f64": -0.6}},
}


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


class VizijFaceNode(Node):

    def __init__(self):
        super().__init__("social_robot_face")

        ws_uri = self.declare_parameter("ws_uri", "ws://127.0.0.1:9000").value
        emotion_config = self.declare_parameter("emotion_config", "").value

        self._current_emotion = "neutral"

        self._ws = VizijWsClient(uri=ws_uri)
        self._ws.start()

        emotion_path = emotion_config if emotion_config else None
        self._emotions = EmotionMapper(emotion_path)

        self.create_service(SetEyes, "~/set_eyes", self._cb_set_eyes)
        self.create_service(Say, "~/say", self._cb_say)
        self.create_service(LookInDirection, "~/look", self._cb_look)
        self.create_service(TiltHead, "~/tilt", self._cb_tilt)
        self.create_service(SetJoint, "~/set_joint", self._cb_set_joint)
        self.create_service(Pause, "~/pause", self._cb_pause)
        self.create_service(RunBehavior, "~/run_behavior", self._cb_behavior)
        self.create_service(Trigger, "~/home", self._cb_home)
        self.create_service(Trigger, "~/reset", self._cb_reset)

        self.create_subscription(String, "~/emotion", self._cb_emotion_topic, 10)

        self.get_logger().info(
            f"Vizij face bridge ready (ws={ws_uri}, emotions={len(self._emotions.keys())})"
        )

    def _cb_emotion_topic(self, msg: String):
        emotion = msg.data.strip().lower()
        self.get_logger().info(f"emotion topic -> {emotion}")
        self._apply_emotion(emotion)

    def _apply_emotion(self, emotion: str):
        values = self._emotions.lookup(emotion)
        if values is None:
            self.get_logger().warn(f"unknown emotion: {emotion}")
            return False
        zero = {}
        for _, v in self._emotions.all().items():
            for k in v:
                if k.endswith(".weight"):
                    zero[k] = {"f64": 0.0}
        zero.update(values)
        self._current_emotion = emotion
        self._ws.set_slot_values(zero)
        return True

    def _cb_set_eyes(self, req, res):
        ok = self._apply_emotion(req.emotion)
        res.success = ok
        res.message = "ok" if ok else f"unknown emotion: {req.emotion}"
        return res

    def _cb_say(self, req, res):
        self._ws.set_slot_values({
            "standard/mouth/pos/x": {"f64": 0.5},
        })
        threading.Thread(
            target=self._delayed_return_to_neutral,
            args=("standard/mouth/pos/x", 1.5),
            daemon=True,
        ).start()
        res.success = True
        res.message = "ok"
        return res

    def _cb_look(self, req, res):
        direction = req.direction.lower().replace(" ", "_")
        if direction in GAZE_MAP:
            self._ws.set_slot_values(GAZE_MAP[direction])
            res.success = True
            res.message = f"gaze: {direction}"
        else:
            res.success = False
            res.message = f"unknown direction: {direction}"
        return res

    def _cb_tilt(self, req, res):
        direction = req.direction.lower()
        amount = req.amount.lower() if req.amount else "small"
        scale = {"small": 0.3, "medium": 0.5, "large": 0.7}.get(amount, 0.3)

        tilt_map = {
            "up":     {"standard/left_eye/pos/y": {"f64": scale}, "standard/right_eye/pos/y": {"f64": scale}},
            "down":   {"standard/left_eye/pos/y": {"f64": -scale}, "standard/right_eye/pos/y": {"f64": -scale}},
            "left":   {"standard/left_eye/pos/x": {"f64": -scale}, "standard/right_eye/pos/x": {"f64": -scale}},
            "right":  {"standard/left_eye/pos/x": {"f64": scale}, "standard/right_eye/pos/x": {"f64": scale}},
        }

        if direction in ("middle", "reset", "home"):
            self._ws.set_slot_values({
                "standard/left_eye/pos/x": {"f64": 0.0},
                "standard/left_eye/pos/y": {"f64": 0.0},
                "standard/right_eye/pos/x": {"f64": 0.0},
                "standard/right_eye/pos/y": {"f64": 0.0},
            })
        elif direction in tilt_map:
            self._ws.set_slot_values(tilt_map[direction])
        else:
            res.success = False
            res.message = f"unknown tilt direction: {direction}"
            return res
        res.success = True
        res.message = "ok"
        return res

    def _cb_set_joint(self, req, res):
        path = req.joint
        if not path.startswith("standard/"):
            path = f"standard/vizij/{path}"
        self._ws.set_slot_values({path: {"f64": req.position}})
        res.success = True
        res.message = "ok"
        return res

    def _cb_pause(self, req, res):
        time.sleep(req.milliseconds / 1000.0)
        res.success = True
        res.message = "ok"
        return res

    def _cb_behavior(self, req, res):
        name = req.name.lower()
        path = find_behavior_script(name)
        if path is None:
            res.success = False
            res.message = f"behavior not found: {name}"
            return res
        threading.Thread(
            target=self._run_behavior_script, args=(path,), daemon=True
        ).start()
        res.success = True
        res.message = f"started: {name}"
        return res

    def _run_behavior_script(self, path: str):
        with open(path) as f:
            script = json.load(f)
        actions = script.get("actionList", [])
        for action in actions:
            name = action["name"]
            args = action.get("args", [])
            if name == "SetEyes":
                self._apply_emotion(args[0] if args else "neutral")
            elif name == "SayText":
                self._ws.set_slot_values({
                    "standard/vizij/mouth/open": {"f64": 0.5},
                })
                time.sleep(1.0)
                self._apply_emotion(self._current_emotion)
            elif name == "LookInDirection":
                direction = args[0].lower() if args else "center"
                if direction in GAZE_MAP:
                    self._ws.set_slot_values(GAZE_MAP[direction])
            elif name == "TiltHead":
                self._cb_tilt(None, None)
            elif name == "Pause":
                ms = int(args[0]) if args else 0
                time.sleep(ms / 1000.0)
            elif name == "Home":
                self._cb_home(None, None)
            else:
                self.get_logger().warn(f"face: unhandled action {name}")
            time.sleep(0.1)

    def _cb_home(self, req, res):
        self._apply_emotion("neutral")
        self._ws.set_slot_values({
            "standard/left_eye/pos/x": {"f64": 0.0},
            "standard/left_eye/pos/y": {"f64": 0.0},
            "standard/right_eye/pos/x": {"f64": 0.0},
            "standard/right_eye/pos/y": {"f64": 0.0},
        })
        if res:
            res.success = True
            res.message = "ok"
        return res

    def _cb_reset(self, req, res):
        self._ws.invoke_reset()
        res.success = True
        res.message = "ok"
        return res

    def _delayed_return_to_neutral(self, path: str, delay: float):
        time.sleep(delay)
        self._ws.set_slot_values({path: {"f64": 0.0}})

    def destroy_node(self):
        self._ws.stop()
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = VizijFaceNode()
    executor = MultiThreadedExecutor(num_threads=4)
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
