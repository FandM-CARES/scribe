import time
from std_msgs.msg import Float64, String

from .quori_backend import QuoriBackend


JOINT_TOPICS = {
    'neck_joint':        '/sim/neck_joint_pos_cmd',
    'pan_joint':         '/sim/pan_joint_pos_cmd',
    'tilt_joint':        '/sim/tilt_joint_pos_cmd',
    'left_wheel_joint':  '/sim/left_wheel_joint_vel_cmd',
    'right_wheel_joint': '/sim/right_wheel_joint_vel_cmd',
    'twist_joint':       '/sim/twist_joint_vel_cmd',
}

POSITION_JOINTS = {'neck_joint', 'pan_joint', 'tilt_joint'}

STEPS = 40
DELAY = 0.02


class GazeboBackend(QuoriBackend):

    def __init__(self, node):
        self._publishers = {}
        for name, topic in JOINT_TOPICS.items():
            self._publishers[name] = node.create_publisher(Float64, topic, 10)
        self._say_pub = node.create_publisher(String, '/social_robot/spoken_text', 10)
        self._last_pos = {}

    def set_joint(self, name, position):
        if name not in self._publishers:
            print(f"  [warn] unknown joint: {name}")
            return False
        msg = Float64()
        msg.data = float(position)
        self._publishers[name].publish(msg)
        print(f"  {name} -> {position}")
        return True

    def set_joints(self, joints, delay=None) -> bool:
        d = DELAY if delay is None else delay
        if isinstance(joints, list):
            return self._set_joints_trajectory(joints, delay=delay)
        if not joints:
            return True
        smooth_joints = {n: p for n, p in joints.items() if n in POSITION_JOINTS}
        instant_joints = {n: p for n, p in joints.items() if n not in POSITION_JOINTS}

        for i in range(1, STEPS + 1):
            t = i / STEPS
            smooth = t * t * (3 - 2 * t)
            for name, pos in smooth_joints.items():
                if name not in JOINT_TOPICS:
                    continue
                last = self._last_pos.get(name, 0.0)
                msg = Float64()
                msg.data = last + (float(pos) - last) * smooth
                self._publishers[name].publish(msg)
            if i < STEPS:
                time.sleep(d)

        for name, pos in smooth_joints.items():
            if name in JOINT_TOPICS:
                self._last_pos[name] = float(pos)
                print(f"  {name} -> {pos}")

        for name, pos in instant_joints.items():
            self.set_joint(name, pos)

        return True

    def _set_joints_trajectory(self, waypoints: list[dict[str, float]], delay=None) -> bool:
        if not waypoints:
            return True
        d = DELAY if delay is None else delay

        def full_state(wp, prev):
            return {**prev, **{n: float(p) for n, p in wp.items() if n in POSITION_JOINTS}}

        all_instant = {}
        for wp in waypoints:
            all_instant.update({n: float(p) for n, p in wp.items() if n not in POSITION_JOINTS})

        segments = len(waypoints)
        total_steps = STEPS * segments

        current = dict(self._last_pos)
        for seg_idx, wp in enumerate(waypoints):
            target = full_state(wp, current)
            seg_start = seg_idx * STEPS
            for i in range(1, STEPS + 1):
                t = i / STEPS
                smooth = t * t * (3 - 2 * t)
                for name in POSITION_JOINTS:
                    if name not in JOINT_TOPICS:
                        continue
                    last_val = current.get(name, 0.0)
                    target_val = target.get(name, last_val)
                    msg = Float64()
                    msg.data = last_val + (target_val - last_val) * smooth
                    self._publishers[name].publish(msg)
                step_idx = seg_start + i
                if step_idx < total_steps:
                    time.sleep(d)
            current = target

        for name, val in current.items():
            self._last_pos[name] = val
            if name in waypoints[-1]:
                print(f"  {name} -> {val}")

        for name, pos in all_instant.items():
            self.set_joint(name, pos)

        return True

    def say(self, text):
        msg = String()
        msg.data = text
        self._say_pub.publish(msg)
        print(f"  [Quori]: {text}")

    def set_eyes(self, emotion):
        print(f"  [Quori eyes]: {emotion}")
