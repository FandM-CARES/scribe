from .nao_backend import NaoBackend
from .posture_monitor import LegPostureMonitor


class RealNaoBackend(NaoBackend):
    """Drives a real NAO by publishing to naoqi_driver2's ROS 2 topics
    (/speech and /joint_angles) rather than opening a NAOqi session itself.

    naoqi_driver2 is not included in this repo and must already be running
    and connected to the robot; see the root README. Its repo is named
    naoqi_driver2, but the ROS package it builds is naoqi_driver.

    Tested on a NAO V6.0 with NAOqi 2.8.6.23 (SayText, LookInDirection and
    PointAt). With other NAOqi versions or driver builds, test at low speed
    with the robot on a stand first.

    NAO's LEDs aren't used: emotions are expressed through posture instead
    (see NaoRobot.set_eyes).
    """

    def __init__(self, node, nao_ip: str, nao_port: int = 9559):
        # nao_ip/nao_port don't open a connection: naoqi_driver must be
        # launched separately with the robot's address. They're kept so the
        # launch arguments match the Misty and Quori backends.
        self._node = node
        self._nao_ip = nao_ip
        self._nao_port = nao_port

        try:
            from naoqi_bridge_msgs.msg import JointAnglesWithSpeed
        except ImportError as e:
            raise RuntimeError(
                "naoqi_bridge_msgs not found. This backend requires "
                "naoqi_driver2 (and its naoqi_bridge_msgs package) cloned "
                "and built alongside this repo — see the 'External "
                "dependency: naoqi_driver2' section of the root README."
            ) from e

        from std_msgs.msg import String

        self._JointAnglesWithSpeed = JointAnglesWithSpeed
        self._speech_pub = node.create_publisher(String, "/speech", 10)
        self._joint_pub = node.create_publisher(JointAnglesWithSpeed, "/joint_angles", 10)
        self._String = String
        self._posture_monitor = LegPostureMonitor(node)

    def lower_body_safe(self) -> bool:
        return self._posture_monitor.lower_body_safe()

    def set_joint(self, name, angle, speed=0.1):
        return self.set_joints({name: angle}, speed)

    def set_joints(self, joints: dict, speed: float = 0.1) -> bool:
        msg = self._JointAnglesWithSpeed()
        msg.joint_names = list(joints.keys())
        msg.joint_angles = [float(a) for a in joints.values()]
        msg.speed = float(speed)
        msg.relative = 0
        self._joint_pub.publish(msg)
        for name, angle in joints.items():
            self._node.get_logger().info(f"  {name} -> {angle:.3f} rad")
        return True

    def say(self, text):
        self._speech_pub.publish(self._String(data=text))
        self._node.get_logger().info(f"  [NAO]: {text}")
