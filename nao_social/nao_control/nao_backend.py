from abc import ABC, abstractmethod


class NaoBackend(ABC):
    """Low-level actuation only. Not a 1:1 mirror of the /social_robot/*
    service set — e.g. set_joint has no corresponding ROS service; it's used
    internally by NaoRobot to implement the higher-level actions."""

    @abstractmethod
    def set_joint(self, name: str, angle: float, speed: float = 0.1) -> bool:
        ...

    def set_joints(self, joints: dict[str, float], speed: float = 0.1) -> bool:
        ok = True
        for name, angle in joints.items():
            ok = self.set_joint(name, angle, speed) and ok
        return ok

    @abstractmethod
    def say(self, text: str):
        ...

    def lower_body_safe(self) -> bool:
        """Whether it's currently safe to move hip/knee joints for body-
        posture emotion cues. Default True (dry-run has no robot to
        destabilize); RealNaoBackend overrides this with an actual check —
        see posture_monitor.py."""
        return True
