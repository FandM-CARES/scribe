"""Safety check before hip/knee (body posture) emotion cues on a real NAO.

Moving the hips or knees can destabilize a standing robot, and makes no
sense if it's sitting or crouched. This monitor uses two topics that
naoqi_driver2 already publishes:

  - /joint_states: current LHipPitch/RHipPitch/LKneePitch/RKneePitch angles.
  - /diagnostics: per-joint "Stiffness" values under statuses named
    "naoqi_driver_joints:<JointName>". Stiffness near 0 means the motor
    isn't holding its position.

Rather than assume what "standing" angles are, it records the leg angles
from the first reading and treats "close to those" as safe, so start the
node with the robot standing. If the legs drift (it sat down, was picked
up, ...), body cues are skipped until it's back. Readings older than
MAX_DATA_AGE count as missing, so a lost connection fails safe.

The /diagnostics names and the "Stiffness" key come from naoqi_driver2's
source (src/converters/diagnostics.cpp) and haven't been checked against a
live robot; confirm with `ros2 topic echo /diagnostics` before relying on it.
"""

LEG_JOINTS = ("LHipPitch", "RHipPitch", "LKneePitch", "RKneePitch")

STIFFNESS_THRESHOLD = 0.5   # naoqi stiffness is 0.0 (limp) to 1.0 (full power)
DRIFT_TOLERANCE = 0.15      # rad; how far from the startup snapshot is still "standing"
MAX_DATA_AGE = 2.0          # seconds; older than this counts as disconnected/stale


class LegPostureMonitor:

    def __init__(self, node):
        self._node = node
        self._reference = {}       # joint name -> angle snapshot at first valid reading
        self._last_positions = {}  # joint name -> latest angle
        self._last_stiffness = {}  # joint name -> latest stiffness
        self._joint_states_time = None
        self._diagnostics_time = None

        from sensor_msgs.msg import JointState
        from diagnostic_msgs.msg import DiagnosticArray

        node.create_subscription(JointState, "/joint_states", self._on_joint_states, 10)
        node.create_subscription(DiagnosticArray, "/diagnostics", self._on_diagnostics, 10)

    def _on_joint_states(self, msg):
        for name, pos in zip(msg.name, msg.position):
            if name in LEG_JOINTS:
                self._last_positions[name] = pos
                self._reference.setdefault(name, pos)
        self._joint_states_time = self._node.get_clock().now()

    def _on_diagnostics(self, msg):
        for status in msg.status:
            name = status.name.replace("naoqi_driver_joints:", "", 1)
            if name not in LEG_JOINTS:
                continue
            for kv in status.values:
                if kv.key == "Stiffness":
                    try:
                        self._last_stiffness[name] = float(kv.value)
                    except ValueError:
                        pass
        self._diagnostics_time = self._node.get_clock().now()

    def _fresh(self, last_time) -> bool:
        if last_time is None:
            return False
        age = (self._node.get_clock().now() - last_time).nanoseconds / 1e9
        return age <= MAX_DATA_AGE

    def lower_body_safe(self) -> bool:
        """False (the safe default) until we've positively confirmed the legs
        are stiff, still close to how they were when this node started, and
        that confirmation is recent — not stale/disconnected data."""
        if not self._fresh(self._joint_states_time) or not self._fresh(self._diagnostics_time):
            return False
        if not all(j in self._last_positions for j in LEG_JOINTS):
            return False
        if not all(j in self._last_stiffness for j in LEG_JOINTS):
            return False
        if any(self._last_stiffness[j] < STIFFNESS_THRESHOLD for j in LEG_JOINTS):
            return False
        return all(
            abs(self._last_positions[j] - self._reference[j]) <= DRIFT_TOLERANCE
            for j in LEG_JOINTS
        )
