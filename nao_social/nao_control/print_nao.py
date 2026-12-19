from .nao_backend import NaoBackend


class PrintNaoBackend(NaoBackend):
    """Dry-run backend: logs what would be sent to the robot instead of
    sending it. No NAOqi/naoqi_driver2 dependency, no hardware needed —
    lets action scripts be exercised end-to-end without a physical NAO."""

    def set_joint(self, name, angle, speed=0.1):
        print(f"  [nao:print] set_joint {name} -> {angle:.3f} rad @ speed {speed}")
        return True

    def say(self, text):
        print(f"  [nao:print] say: {text}")
