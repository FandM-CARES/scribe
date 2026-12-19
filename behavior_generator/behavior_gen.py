import argparse
import json
import io
import os
import wave
import subprocess
import sounddevice as sd
from google import genai
from google.genai import types
from speech_to_text import transcribe_wav_bytes



client = genai.Client()

RECORD_SECONDS = 5
SAMPLE_RATE = 16000


RUN_ACTION = ["ros2", "run", "social_robot_script_processor", "run_action"]


def validate_script(action_script):
    """Validates and normalizes a Gemini-generated action script before execution.

    This is the place to add guardrails for whatever quirks show up in
    Gemini's output before it reaches executeActionScript.
    """
    for action in action_script:
        # subprocess.run requires every argv element to be a string, but
        # Gemini sometimes returns numeric args (e.g. Pause milliseconds)
        # as a JSON number instead of a string.
        action["args"] = [str(a) for a in action.get("args", [])]
    return action_script


def executeActionScript(action_script):
    """Calls robot services directly for each action."""
    for action in action_script:
        name = action["name"]
        args = action.get("args", [])
        try:
            subprocess.run([*RUN_ACTION, name, *args], timeout=15)
        except Exception as e:
            print(f"Error executing {name}: {e}")

def get_gemini_actions(question, robot=None):
    """Calls Gemini to get robot behaviors and speech as a JSON array."""
    robot_descriptor = load_robot_descriptor(robot)
    examples = load_example_scripts()
    example_text = ""
    if examples:
        example_text = (
            "\n\nHere are some example scripts for reference. If the request "
            "closely matches the intent of one of these examples, closely "
            "mirror that example's sequence of actions, including its "
            "structure and repetition, rather than improvising a different "
            "pattern:\n"
        ) + "\n".join(
            json.dumps(ex, indent=2) for ex in examples
        )
    system_prompt = """You are a social robot. You are receiving voice commands about how to behave.  Your task is to translate these commands into actions for you to perform.
Your response must be in the following javascript format: [{ \"name\": \"action_name\", \"args\": [\"list\", \"of\", \"args\"] }] \nThe action_name must be one of the following: SetEyes, SayText, LookInDirection, PointAt, TiltHead, Pause. The args must be valid for the given action_name. For example, if the action_name is SetEyes, the args must be one of: happy, confused, thinking, scared, terrified, love, looking, surprised, or default. If the action_name is LookInDirection, the args must be a direction (center, up, down, left, right, upperLeft, upperRight, lowerLeft, lowerRight). LookInDirection can also be useful for head gestures. If the action_name is PointAt, the args must be a direction (default, up, down, left, right, upperLeft, upperRight, lowerLeft, lowerRight) and a limb (left, right, both). If the action_name is TiltHead, which rotates the head around the roll axis -- tilting an ear toward a shoulder -- without changing the direction the robot is looking, the args must be a direction (left, right, middle) and an amount (small, medium, large). This is a different axis of motion than LookInDirection, which turns the head to look toward a direction. Not every robot body can perform a roll-axis tilt, so for any repeated or alternating head motion, prefer LookInDirection over repeating TiltHead. If the action_name is Pause, the args must be a number representing milliseconds to pause for. Be sure to add small pauses after each action (other than SayText) to give time for the action to execute. ALWAYS return to a neutral state with the arms down and eyes neutral when done. Your response should only include the actions to perform and no additional text. Do not include any explanations or justifications for your actions. Do not include any text that is not part of the actions. Do not include any text that is not part of the actions. Do not include any indication that the string is json, and do not include any newline characters or other formatting Your response should be a valid JSON array of action objects. Each action object should have a name and args field. The name field should be a string representing the action name. The args field should be an array of strings representing the arguments for the action. Do not include any other fields in the action objects. Do not include any additional text in your response. Make sure to include a SayText action that answers the question directly, and use the other actions to add emphasis and engagement to your response. Do not collect any personal user information. Use the allowed gestures to be more interactive. Each speech response should be around 50 words or less.
"""
    if robot_descriptor:
        system_prompt += "\n\n" + robot_descriptor
    system_prompt += example_text
    try:
        print("Sending...")
        response = client.models.generate_content(
            model="gemini-3.1-flash-lite",
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
            ),
            contents=f"Q: {question}\nA:"
        )
        clean_json = response.text.replace("```json", "").replace("```", "").strip()
        print(f"Received: {clean_json}")
        return json.loads(clean_json)
    except Exception as e:
        print(f"Gemini Error: {e}")
        return [{"name": "SayText", "args": ["I'm sorry, I'm having trouble thinking right now."]}]


def record_and_transcribe(duration=RECORD_SECONDS, sample_rate=SAMPLE_RATE):
    """Records audio from the microphone and transcribes it using Google STT."""
    print(f"Recording for {duration} seconds...")
    recording = sd.rec(int(duration * sample_rate), samplerate=sample_rate, channels=1, dtype="int16")
    sd.wait()

    wav_buffer = io.BytesIO()
    with wave.open(wav_buffer, "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(recording.tobytes())

    return transcribe_wav_bytes(wav_buffer.getvalue())


SCRIPT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "example_action_scripts")
ROBOT_DESCRIPTOR_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "robot_descriptors")


def load_example_scripts():
    """Loads the actionList from each JSON action script as a flat-array example."""
    examples = []
    if not os.path.isdir(SCRIPT_DIR):
        return examples
    for filename in sorted(os.listdir(SCRIPT_DIR)):
        if filename.endswith(".json"):
            try:
                with open(os.path.join(SCRIPT_DIR, filename)) as f:
                    examples.append(json.load(f)["actionList"])
            except Exception:
                pass
    return examples


def load_robot_descriptor(name):
    """Loads a freeform robot capability descriptor by name, if given."""
    if not name:
        return ""
    path = os.path.join(ROBOT_DESCRIPTOR_DIR, f"{name}.txt")
    if not os.path.isfile(path):
        return ""
    with open(path) as f:
        return f.read().strip()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--text", help="Skip mic recording and use this question instead")
    parser.add_argument("--robot", help="Name of a robot descriptor in robot_descriptors/ to constrain behavior generation")
    args = parser.parse_args()

    if args.text:
        question = args.text
    else:
        question = record_and_transcribe()
    print(f"Question: {question}")

    action_script = get_gemini_actions(question, robot=args.robot)
    action_script = validate_script(action_script)
    executeActionScript(action_script)


if __name__ == "__main__":
    main()
