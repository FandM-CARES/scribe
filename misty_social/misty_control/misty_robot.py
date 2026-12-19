import json
import time

from .misty_backend import MistyBackend


EMOTIONS = {
    "default":    "default",
    "happy":      "happy",
    "sad":        "sad",
    "angry":      "angry",
    "surprised":  "surprised",
    "confused":   "confused",
    "thinking":   "thinking",
    "love":       "love",
    "looking":    "looking",
    "sleepy":     "sleepy",
    "concerned":  "concerned",
    "neutral":    "neutral",
    "scared":     "fear",
    "terrified":  "fear",
}

JOINT_HOME = {
    "NECK_JOINT": 0.0,
    "HEAD_JOINT": 0.0,
    "TILT_JOINT": 0.0,
    "LEFT_ARM_CONNECTOR_JOINT": 0.628,
    "RIGHT_ARM_CONNECTOR_JOINT": 0.628,
}

LOOK_MAP = {
    "upperleft":  {"NECK_JOINT": 0.6, "HEAD_JOINT": -0.698},
    "up":         {"NECK_JOINT": 0.0, "HEAD_JOINT": -0.698},
    "upperright": {"NECK_JOINT": -0.6, "HEAD_JOINT": -0.698},
    "left":       {"NECK_JOINT": 1.0, "HEAD_JOINT": 0.0},
    "center":     {"NECK_JOINT": 0.0, "HEAD_JOINT": 0.0},
    "right":      {"NECK_JOINT": -1.0, "HEAD_JOINT": 0.0},
    "lowerleft":  {"NECK_JOINT": 0.6, "HEAD_JOINT": 0.436},
    "down":       {"NECK_JOINT": 0.0, "HEAD_JOINT": 0.436},
    "lowerright": {"NECK_JOINT": -0.6, "HEAD_JOINT": 0.436},
}

POINT_MAP = {
     "up": -1.4,
     "down": 0.418,
     "left": 0.0,
     "right": 0.0,
     "upperleft": -1.4,
     "lowerleft": 0.418,
     "upperright": -1.4,
     "lowerright": 0.418,
     "default": 1.04
}

ARM_MAP = {
    "left": ["LEFT_ARM_CONNECTOR_JOINT"],
    "right": ["RIGHT_ARM_CONNECTOR_JOINT"],
    "both": ["LEFT_ARM_CONNECTOR_JOINT", "RIGHT_ARM_CONNECTOR_JOINT"]
}

class MistyRobot:

    def __init__(self, backend: MistyBackend):
        self._b = backend

    def say_text(self, text):
        self._b.say(text)

    def look_in_direction(self, direction):
        direction = direction.lower()
        if direction in LOOK_MAP:
            self._b.set_joints(LOOK_MAP[direction])
        else:
            print(f"  [warn] unknown direction: {direction}")

    def point_at(self, direction, arm=None):
        if arm is None:
            arm = "both"
        direction = direction.lower()
        if arm in ARM_MAP and direction in POINT_MAP:
            joints = {j:POINT_MAP[direction] for j in ARM_MAP[arm]}
            self._b.set_joints(joints)
        else:
            print(f"  [warn] unknown point direction: {direction}")

    def tilt_head(self, direction, amount="small"):
        direction = direction.lower()
        scale = 0.35
        if isinstance(amount, str):
            scales = {"small": 0.3, "medium": 0.5, "large": 0.8}
            scale = scales.get(amount, 0.3)
        else:
            scale = min(float(amount), 1.0)
        if direction == "middle":
            self._b.set_joints(JOINT_HOME)
        elif direction == "left":
            self._b.set_joints({"TILT_JOINT": 0.65 * scale})
        elif direction == "right":
            self._b.set_joints({"TILT_JOINT": -0.65 * scale})
        else:
            print(f"  [warn] unknown tilt direction: {direction}")

    def set_eyes(self, emotion):
        emotion = emotion.lower()
        if emotion not in EMOTIONS:
            print(f"  [warn] unknown emotion: {emotion}")
            return
        self._b.set_eyes(emotion)

    def pause(self, ms):
        time.sleep(int(ms) / 1000.0)

    def home(self):
        self._b.set_joints(JOINT_HOME)

    def run_script(self, actions):
        for action in actions:
            name = action["name"]
            args = action.get("args", [])
            if name == "SayText":
                self.say_text(*args)
            elif name == "PointAt":
                self.point_at(*args)
            elif name == "LookInDirection":
                self.look_in_direction(*args)
            elif name == "Pause":
                self.pause(*args)
            elif name == "TiltHead":
                self.tilt_head(*args)
            elif name == "SetEyes":
                self.set_eyes(*args)
            elif name == "SetJoint":
                self._b.set_joint(args[0], float(args[1]))
            elif name == "Home":
                self.home()
            else:
                print(f"  [warn] unknown action: {name}")
