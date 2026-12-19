from abc import ABC, abstractmethod


class MistyBackend(ABC):

    @abstractmethod
    def set_joint(self, name: str, position: float) -> bool:
        ...

    def set_joints(self, joints: dict[str, float]) -> bool:
        ok = True
        for name, pos in joints.items():
            ok = self.set_joint(name, pos) and ok
        return ok

    @abstractmethod
    def say(self, text: str):
        ...

    @abstractmethod
    def set_eyes(self, emotion: str):
        ...
