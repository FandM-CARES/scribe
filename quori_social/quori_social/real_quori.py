from .quori_backend import QuoriBackend


class RealQuoriBackend(QuoriBackend):

    def __init__(self, node=None):
        self._node = node

    def set_joint(self, name, position):
        print(f"  [Real Quori] {name} -> {position}")
        return True

    def say(self, text):
        print(f"  [Real Quori]: {text}")

    def set_eyes(self, emotion):
        print(f"  [Real Quori eyes]: {emotion}")
