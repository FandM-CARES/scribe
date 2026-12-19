from abc import ABC, abstractmethod


class QuoriBackend(ABC):

    @abstractmethod
    def set_joint(self, name: str, position: float) -> bool:
        ...

    def set_joints(self, joints, delay=None) -> bool:
        if isinstance(joints, dict):
            ok = True
            for name, pos in joints.items():
                ok = self.set_joint(name, pos) and ok
            return ok
        if isinstance(joints, list):
            ok = True
            for wp in joints:
                ok = self.set_joints(wp, delay=delay) and ok
            return ok
        return False

    @abstractmethod
    def say(self, text: str):
        ...

    @abstractmethod
    def set_eyes(self, emotion: str):
        ...
