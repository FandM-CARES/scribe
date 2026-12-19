import json


# Maps social_robot_interfaces emotion names to hugo_rigged.glb poses.
# The hugo model has these Emotion-group poses: neutral, surprise, sleepy, angry, concerned, sad, happy.
# Weight paths use no "standard/" prefix — just "emotions/<name>.weight".
# Eye position paths use "standard/left_eye/pos/x" etc. (these work correctly).
#
# Confirmed against the actual working reference setup (tutorial-fullscreen-face
# + its custom vite.ws-plugin.ts relay, 2026-10-01) -- NOT the Tauri
# vizij-standalone app, which uses a different bridge/protocol entirely and
# a different avatar (Hugo_Current.glb's baked "poses/pose_<name>.weight").
# These "emotions/*" and "standard/*" paths are a convention the
# tutorial-fullscreen-face React app itself interprets -- they don't need to
# exist as literal glb morph targets.


class EmotionMapper:

    def __init__(self, mapping_path=None):
        self._mapping = self._default_mapping()
        if mapping_path:
            self._load(mapping_path)

    def _default_mapping(self):
        return {
            "neutral": {
                "emotions/neutral.weight": {"f64": 1.0},
                "standard/left_eye/pos/x": {"f64": 0.0},
                "standard/left_eye/pos/y": {"f64": 0.0},
                "standard/right_eye/pos/x": {"f64": 0.0},
                "standard/right_eye/pos/y": {"f64": 0.0},
            },
            "happy": {
                "emotions/happy.weight": {"f64": 1.0},
            },
            "sad": {
                "emotions/sad.weight": {"f64": 1.0},
            },
            "angry": {
                "emotions/angry.weight": {"f64": 1.0},
            },
            "surprised": {
                "emotions/surprise.weight": {"f64": 1.0},
            },
            "fear": {
                "emotions/surprise.weight": {"f64": 1.0},
            },
            "disgust": {
                "emotions/angry.weight": {"f64": 1.0},
            },
            "thinking": {
                "emotions/neutral.weight": {"f64": 1.0},
            },
            "love": {
                "emotions/happy.weight": {"f64": 1.0},
            },
            "confused": {
                "emotions/concerned.weight": {"f64": 1.0},
            },
            "terrified": {
                "emotions/concerned.weight": {"f64": 1.0},
            },
            "scared": {
                "emotions/concerned.weight": {"f64": 1.0},
            },
            "default": {
                "emotions/neutral.weight": {"f64": 1.0},
                "standard/left_eye/pos/x": {"f64": 0.0},
                "standard/left_eye/pos/y": {"f64": 0.0},
                "standard/right_eye/pos/x": {"f64": 0.0},
                "standard/right_eye/pos/y": {"f64": 0.0},
            },
            "looking": {
                "emotions/neutral.weight": {"f64": 1.0},
            },
            "sleepy": {
                "emotions/sleepy.weight": {"f64": 1.0},
            },
            "concerned": {
                "emotions/concerned.weight": {"f64": 1.0},
            },
        }

    def _load(self, path):
        with open(path) as f:
            custom = json.load(f)
        self._mapping.update(custom)

    def lookup(self, emotion: str) -> dict[str, dict] | None:
        return self._mapping.get(emotion.lower())

    def keys(self):
        return list(self._mapping.keys())

    def all(self):
        return self._mapping
