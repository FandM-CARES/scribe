# social_robot_face_vizij — Vizij Face Bridge for Social Robots

## Purpose

Bridges `social_robot_interfaces` (robot-agnostic) to Vizij's WebSocket face
control endpoint. Works with any robot using these interfaces — Quori, Misty,
or custom.

## How It Works

```
behavior script → social_robot_interfaces services → vizij_face_node
                                                         │
                                                    websocket-client
                                                         │
                                                 vizij-standalone (port 9000)
                                                         │
                                                    3D face render
```

## Services (namespace: `/social_robot_face/`)

| Service     | Type                          | Effect                              |
|-------------|-------------------------------|-------------------------------------|
| `set_eyes`  | `SetEyes`                     | Set facial expression               |
| `say`       | `Say`                         | Trigger talking animation           |
| `look`      | `LookInDirection`             | Steer eye gaze direction            |
| `tilt`      | `TiltHead`                    | Tilt head/gaze                      |
| `set_joint` | `SetJoint`                    | Set any Vizij path directly         |
| `pause`     | `Pause`                       | Sleep (blocks the caller)           |
| `home`      | `Trigger`                     | Reset face to neutral               |
| `reset`     | `Trigger`                     | Full Vizij runtime reset            |
| `run_behavior` | `RunBehavior`              | Run a JSON behavior script          |

## Emotion Mapping

Default emotions: neutral, happy, sad, angry, fear, surprise, disgust,
thinking, love, confused.

Override with a custom JSON via the `emotion_config` parameter:
```json
{
  "happy": {
    "standard/vizij/joy": {"f64": 1.0}
  }
}
```

## Parameters

| Parameter       | Default                   | Description                |
|-----------------|---------------------------|----------------------------|
| `ws_uri`        | `ws://127.0.0.1:9000`     | Vizij WebSocket endpoint   |
| `emotion_config`| `""`                      | Path to custom emotion map |
| `use_sim_time`  | `true`                    | Use sim time               |

## Running

```bash
# Launch with Gazebo (auto-included in quori_gazebo_social_launch.py)
ros2 launch quori_social quori_gazebo_social_launch.py

# Or standalone
ros2 launch social_robot_face_vizij vizij_face_bridge.launch.py
```

First start vizij-standalone separately:
```bash
cd ~/vizij_ws/vizij-web
pnpm run dev:vizij-standalone -- -- -- --glb /path/to/avatar.glb
```

## Adding to a New Robot

1. Add `social_robot_face_vizij` as an `<exec_depend>` in your robot's
   `package.xml`
2. Add the Node action to your launch file matching the pattern in
   `quori_gazebo_social_launch.py`
3. The face bridge exposes the identical `social_robot_interfaces` services
   — no robot-specific code needed.
