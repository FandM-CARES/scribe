import requests

from .misty_backend import MistyBackend


def _rad2deg(r):
    return round(r * 180 / 3.14159, 1)


EMOTION_IMAGES = {
    "happy":      "e_Joy2.jpg",
    "confused":   "e_Disoriented.jpg",
    "thinking":   "e_Thinking.jpg",
    "scared":     "e_Fear.jpg",
    "terrified":  "e_Terror.jpg",
    "love":       "e_Love.jpg",
    "looking":    "e_ContentLeft.jpg",
    "default":    "e_DefaultContent.jpg",
    "surprised":  "e_Surprise.jpg",
}


class RealMistyBackend(MistyBackend):

    def __init__(self, ip: str, port: int = 80):
        self._base = f"http://{ip}:{port}/api"

    def set_joint(self, name, position):
        return self.set_joints({name: position})

    def set_joints(self, joints: dict[str, float]) -> bool:
        pitch = joints.get("HEAD_JOINT")
        yaw = joints.get("NECK_JOINT")
        roll = joints.get("TILT_JOINT")
        left_arm = joints.get("LEFT_ARM_CONNECTOR_JOINT")
        right_arm = joints.get("RIGHT_ARM_CONNECTOR_JOINT")
        ok = True
        if pitch is not None or yaw is not None or roll is not None:
            r = requests.post(
                f"{self._base}/head",
                json={
                    "Pitch": _rad2deg(pitch) if pitch is not None else 0,
                    "Roll": max(-42.0, min(42.0, _rad2deg(roll))) if roll is not None else 0,
                    "Yaw": _rad2deg(yaw) if yaw is not None else 0,
                    "Velocity": 100,
                },
                timeout=5,
            )
            if r.ok:
                for name in ("HEAD_JOINT", "NECK_JOINT", "TILT_JOINT"):
                    v = joints.get(name)
                    if v is not None:
                        print(f"  {name} -> {v}")
            else:
                print(f"  [err] head: {r.status_code} {r.text}")
                ok = False
        if left_arm is not None or right_arm is not None:
            r = requests.post(
                f"{self._base}/arms/set",
                json={
                    "LeftArmPosition": _rad2deg(left_arm) if left_arm is not None else None,
                    "RightArmPosition": _rad2deg(right_arm) if right_arm is not None else None,
                    "LeftArmVelocity": 100,
                    "RightArmVelocity": 100,
                },
                timeout=5,
            )
            if r.ok:
                for name in ("LEFT_ARM_CONNECTOR_JOINT", "RIGHT_ARM_CONNECTOR_JOINT"):
                    v = joints.get(name)
                    if v is not None:
                        print(f"  {name} -> {v}")
            else:
                print(f"  [err] arms: {r.status_code} {r.text}")
                ok = False
        return ok

    def say(self, text):
        r = requests.post(
            f"{self._base}/tts/speak", json={"text": text}, timeout=5
        )
        if r.ok:
            print(f"  [Misty]: {text}")
        else:
            print(f"  [err] tts: {r.status_code} {r.text}")

    def set_eyes(self, emotion):
        fname = EMOTION_IMAGES.get(emotion.lower(), "e_DefaultContent.jpg")
        r = requests.post(
            f"{self._base}/images/display",
            json={"FileName": fname},
            timeout=5,
        )
        if r.ok:
            print(f"  [Misty eyes]: {emotion}")
        else:
            print(f"  [err] eyes: {r.status_code} {r.text}")
