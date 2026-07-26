import speech_recognition as sr
print("recognize_whisper" in dir(sr.Recognizer))
import inspect
if "recognize_whisper" in dir(sr.Recognizer):
    print(inspect.signature(sr.Recognizer.recognize_whisper))
