# social_robot_face_vizij

ROS2 bridge between the generic `/social_robot_face/*` service interface
(`SetEyes`, `Say`, `LookInDirection`, `TiltHead`, `SetJoint`, ...) and a Vizij
face rendered in a browser.

## Architecture

```
ROS2 service call -> vizij_face_node.py -> vizij_ws_client.py
    -> ws://127.0.0.1:9000 -> vite.ws-plugin.ts relay -> browser (React hook) -> rendered face
```

The frontend is the `tutorial-fullscreen-face` app from the
[vizij-ai/vizij-web](https://github.com/vizij-ai/vizij-web) monorepo, with two
things added on top (not upstream, not tracked by their repo):

- `apps/tutorial-fullscreen-face/vite.ws-plugin.ts` -- a small `ws`-based relay
  server on port 9000 that rebroadcasts any `set_slot_values` message from one
  connected client (this ROS2 bridge) to all others (the browser tab).
- `apps/tutorial-fullscreen-face/src/hooks/useVizijWsControl.ts` -- the
  browser-side client for that relay; receives `set_slot_values` and applies
  each path/value pair via the runtime's `setInput()`.

## Running the frontend

**IMPORTANT: this must run from `~/vizij_ws/vizij-web-pinned`, not
`~/vizij_ws/vizij-web`.** See "Why pinned" below.

```bash
export PATH="$HOME/tools/node-v20.18.1-linux-x64/bin:$PATH"
cd ~/vizij_ws/vizij-web-pinned
pnpm --filter fullscreen-face dev
```

Open `http://localhost:5173`. The relay listens on port 9000; `vizij_face_node`
connects to `ws://127.0.0.1:9000` by default (`ws_uri` parameter).

## Why pinned (2026-10-01)

`~/vizij_ws/vizij-web` (a fresh clone of `main`) has a real engine regression:
a single `setInput()` / `animateValue()` call is staged internally but is not
reliably flushed to the rendered mesh -- confirmed by direct testing in the
browser console, independent of this ROS2 bridge. Switching between two
non-neutral emotions back-to-back (e.g. `SetEyes("happy")` then
`SetEyes("sad")`) silently did nothing visible on `main`.

`~/vizij_ws/vizij-web-pinned` is a `git worktree` of the same clone, checked
out at commit **`c49ee918321724b6ca20409d2b36dad6331c7480`**
(2026-02-16, "Merge pull request #19 from
vizij-ai/tiago-standalone-vizij-control-web") -- the exact commit a colleague
(mmealey) had working two months prior on a separate machine (mbiti). That
commit is confirmed:
- a real ancestor of current `main` (same history, not a fork),
- before the suspected regression commit `d0b40300` ("feat!: animations tick
  through the Arora device -- retire the JS clip pipeline", 2026-07-18),
- and, empirically, does NOT have the single-call rendering bug: a single
  `setInput`/`animateValue` call renders correctly and immediately.

No workaround or burst-retry logic is needed on this pinned commit -- the
`useVizijWsControl.ts` hook here does a single `setInput()` per value, same as
`usePoseHotkeys.ts`/`useMouseGaze.ts` already do natively in this app.

### Path convention at this commit

Bare semantic paths need a `rig/<faceId>/` prefix (faceId is lowercased, e.g.
`hugo`) before they're valid rig channels -- e.g. `emotions/sad.weight` must
become `rig/hugo/emotions/sad.weight`. This matches exactly what this
version's own `useMouseGaze.ts` and `usePoseHotkeys.ts` do internally.
`useVizijWsControl.ts` applies this same prefix to every incoming path.
`emotion_mapper.py` and the Python-side `GAZE_MAP` are unaffected -- they keep
sending the bare convention; the prefixing happens only in the browser hook.

### To build/rebuild the pinned worktree after a fresh checkout

```bash
cd ~/vizij_ws/vizij-web-pinned
export PATH="$HOME/tools/node-v20.18.1-linux-x64/bin:$PATH"
pnpm install
pnpm run build:packages   # compiles the local @vizij/* workspace packages
```

### If vizij-web upstream fixes the regression

Re-test `~/vizij_ws/vizij-web` (main) the same way: run
`pnpm --filter fullscreen-face dev`, open the console, and confirm a single
`setInput()` call on a real rig path renders without repeating it. If it
does, this pinning and the `rig/<faceId>/` prefix workaround can both be
dropped in favor of main's current path convention (random-hash pose ids
resolved via `@vizij/runtime-react`'s pose-weight fallback map).
