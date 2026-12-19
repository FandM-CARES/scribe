#!/bin/bash
# Sets up the audio routing quori_robot.py's say_text() depends on:
#   flite -> paplay --device=quori_voice (a null sink) -> loopback -> Bluetooth speaker (live listening)
#                                      \-> quori_voice.monitor (clean tap for screen recording)
#
# PulseAudio modules don't persist across reboots/pulseaudio restarts, so run
# this once per session before using the Quori demo. Safe to re-run (checks
# for an existing sink first).
#
# See social_robot_face_vizij/README.md for why this exists (voice quality +
# Bluetooth cutoff) and quori_social/quori_social/quori_robot.py for where
# it's consumed.

set -e

BT_SINK=$(pactl list short sinks | grep bluez_sink | awk '{print $2}' | head -1)

if pactl list short sinks | grep -q "^[0-9]*	quori_voice	"; then
    echo "quori_voice sink already exists, skipping creation"
else
    pactl load-module module-null-sink sink_name=quori_voice sink_properties=device.description=Quori_Voice
    echo "created quori_voice null sink"
fi

if [ -z "$BT_SINK" ]; then
    echo "WARNING: no bluez_sink found -- skipping loopback (you won't hear Quori live, but the recording tap at quori_voice.monitor still works)"
else
    if pactl list short modules | grep -q "module-loopback.*source=quori_voice.monitor sink=$BT_SINK"; then
        echo "loopback to $BT_SINK already exists, skipping"
    else
        pactl load-module module-loopback source=quori_voice.monitor sink="$BT_SINK"
        echo "loopback to $BT_SINK created"
    fi
fi

echo "done. Record from 'quori_voice.monitor' for a clean, Bluetooth-independent tap."
