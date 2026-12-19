import time
import gz.transport13 as gz
from gz.msgs10.double_pb2 import Double

from .misty_backend import MistyBackend


JOINT_TOPIC = "/model/misty/joint/{}/0/cmd_pos"


def _ramp(pub, msg, target, duration=0.5, steps=15):
    current = msg.data
    for i in range(1, steps + 1):
        t = i / steps
        msg.data = current + (target - current) * t
        pub.publish(msg)
        time.sleep(duration / steps)


class GazeboBackend(MistyBackend):

    def __init__(self, node=None):
        self._node = gz.Node()
        self._publishers = {}
        self._joint_positions = {}

    def _publisher(self, topic, msg_type):
        if topic not in self._publishers:
            self._publishers[topic] = self._node.advertise(topic, msg_type)
        return self._publishers[topic]

    def set_joint(self, name, position):
        topic = JOINT_TOPIC.format(name)
        pub = self._publisher(topic, Double)
        for _ in range(20):
            if pub.has_connections():
                break
            time.sleep(0.1)
        msg = Double()
        msg.data = self._joint_positions.get(name, 0.0)
        self._joint_positions[name] = position
        _ramp(pub, msg, position)
        print(f"  {name} -> {position:.2f}")
        return True

    def set_joints(self, joints: dict[str, float]) -> bool:
        if not joints:
            return True
        items = list(joints.items())
        for name, pos in items:
            self.set_joint(name, pos)
            if len(items) > 1:
                time.sleep(0.15)
        return True

    def say(self, text):
        print(f"  [Misty]: {text}")

    def set_eyes(self, emotion):
        print(f"  [Misty eyes]: {emotion}")
