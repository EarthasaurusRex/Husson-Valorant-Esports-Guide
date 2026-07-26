import os
import time
from datetime import datetime
import speech_recognition as sr
import queue
from faster_whisper import WhisperModel
import numpy as np

def get_audio_device():
    print("Available audio input devices:")
    mics = sr.Microphone.list_microphone_names()
    for index, name in enumerate(mics):
        print(f"[{index}] {name}")
    
    while True:
        try:
            choice = input("Enter the index of the microphone you want to use: ")
            index = int(choice)
            if 0 <= index < len(mics):
                return index
            else:
                print("Invalid index. Please select a valid number from the list.")
        except ValueError:
            print("Please enter a valid number.")

def main():
    # Setup directories
    # Script is in Transcriber/, so the vault root is one level up
    script_dir = os.path.dirname(os.path.abspath(__file__))
    vault_root = os.path.dirname(script_dir)
    notes_dir = os.path.join(vault_root, "VOD Notes", "VCT VODs")
    os.makedirs(notes_dir, exist_ok=True)

    print("--- Live VOD Transcriber ---")
    vod_name = input("Enter the name of the VOD (e.g., 'NRG vs LOUD'): ").strip()
    if not vod_name:
        vod_name = "Untitled_VOD"
        
    print("\n--- Additional Context (Optional) ---")
    print("Add specific player names or team names so the AI knows to listen for them.")
    custom_context = input("Enter names (comma separated), or press Enter to skip: ").strip()
    
    # Sanitize filename
    safe_vod_name = "".join([c for c in vod_name if c.isalpha() or c.isdigit() or c==' ']).rstrip()
    date_str = datetime.now().strftime("%Y-%m-%d")
    filename = f"{date_str} - {safe_vod_name}.md"
    filepath = os.path.join(notes_dir, filename)

    print(f"\nTranscripts will be saved to: {filepath}\n")

    device_index = get_audio_device()

    recognizer = sr.Recognizer()
    
    print("\nLoading Faster-Whisper Model (this may take a moment)...")
    try:
        model = WhisperModel("large-v3", device="cuda", compute_type="float16")
    except Exception as e:
        print(f"CUDA unavailable or failed, falling back to CPU: {e}")
        model = WhisperModel("large-v3", device="cpu", compute_type="int8")
        
    print("\nInitializing microphone...")
    try:
        source = sr.Microphone(device_index=device_index)
        with source:
            print("Adjusting for ambient noise... Please wait 2 seconds.")
            recognizer.adjust_for_ambient_noise(source, duration=2)
            
        print("Ready! Start speaking. Press Ctrl+C to stop.")
        
        # Write header if file is new or append
        with open(filepath, "a", encoding="utf-8") as f:
            f.write(f"\n# {vod_name} Notes\n")
            f.write(f"**Date:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")

        # Setup base Whisper prompt
        base_prompt = "Valorant context: Jett, Reyna, Omen, Killjoy, Cypher, Sova, Sage, Phoenix, Brimstone, Viper, Raze, Breach, Skye, Yoru, Astra, KAY/O, Chamber, Neon, Fade, Harbor, Gekko, Deadlock, Iso, Clove, Vyse. Maps: Ascent, Bind, Haven, Split, Icebox, Breeze, Fracture, Pearl, Lotus, Sunset, Abyss. Callouts: Heaven, Hell, Main, Long, Short, Hookah, U-Hall, Lamps, Cubby, Mid, Garage. Weapons: Vandal, Phantom, Operator, Judge, Odin, Ares, Spectre, Stinger, Bulldog, Guardian, Marshal, Outlaw, Classic, Frenzy, Ghost, Sheriff, Shorty."
        if custom_context:
            valorant_prompt = f"{custom_context}. {base_prompt}"
        else:
            valorant_prompt = base_prompt

        audio_queue = queue.Queue()
        
        def callback(recognizer, audio):
            audio_queue.put(audio)
            
        # Start listening in a background thread
        stop_listening = recognizer.listen_in_background(source, callback, phrase_time_limit=15)

        try:
            while True:
                try:
                    # Get audio from queue (blocks until audio is ready)
                    audio = audio_queue.get(timeout=1)
                    
                    # Transcribe using Faster-Whisper with VAD to prevent silence hallucinations
                    audio_data = audio.get_raw_data(convert_rate=16000, convert_width=2)
                    audio_np = np.frombuffer(audio_data, dtype=np.int16).astype(np.float32) / 32768.0
                    
                    segments, _ = model.transcribe(audio_np, initial_prompt=valorant_prompt, vad_filter=True)
                    
                    valid_segments = []
                    for segment in segments:
                        # Ignore segments that are highly likely to be silence/noise
                        if segment.no_speech_prob < 0.6:
                            valid_segments.append(segment.text)
                            
                    text = " ".join(valid_segments)
                    
                    if not text.strip():
                        continue
                    
                    timestamp = datetime.now().strftime("%H:%M:%S")
                    formatted_text = f"- **[{timestamp}]**: {text}\n"
                    
                    print(formatted_text.strip())
                    
                    with open(filepath, "a", encoding="utf-8") as f:
                        f.write(formatted_text)
                        
                except queue.Empty:
                    # Queue is empty, keep looping
                    pass
                except sr.UnknownValueError:
                    # Speech was unintelligible
                    pass
                except sr.RequestError as e:
                    print(f"[API Error]: {e}")
                    
        except KeyboardInterrupt:
            stop_listening(wait_for_stop=False)
            print("\nTranscription stopped by user.")
    except Exception as e:
        print(f"\nAn error occurred: {e}")
        print("Please make sure PyAudio is installed correctly.")
            
if __name__ == "__main__":
    main()
