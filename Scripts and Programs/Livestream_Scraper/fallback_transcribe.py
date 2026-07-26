import os
import sys
import json
import time
from faster_whisper import WhisperModel

def format_time(seconds):
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    if h > 0:
        return f"{h:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"


def main():
    if len(sys.argv) < 3:
        print("Usage: python fallback_transcribe.py <audio_file> <output_json>")
        sys.exit(1)
        
    audio_file = sys.argv[1]
    output_json = sys.argv[2]
    
    print(f"[Fallback Transcriber] Loading Whisper small for {audio_file}...")
    try:
        model = WhisperModel("small", device="cuda", compute_type="float16")
    except Exception as e:
        print(f"[Fallback Transcriber] CUDA unavailable or failed, falling back to CPU: {e}")
        model = WhisperModel("small", device="cpu", compute_type="int8")
        
    print(f"[Fallback Transcriber] Transcribing {audio_file}...")
    segments, info = model.transcribe(audio_file, vad_filter=True)
    
    transcript = []
    for segment in segments:
        if segment.no_speech_prob < 0.6:
            # Format as: {"text", "start", "duration"}
            duration = segment.end - segment.start
            text = segment.text.strip()
            
            # Print live progress
            print(f"[{format_time(segment.start)}] {text}", flush=True)
            
            transcript.append({
                "text": text,
                "start": round(segment.start, 3),
                "duration": round(duration, 3)
            })
            
    print(f"[Fallback Transcriber] Saving {len(transcript)} segments to JSON at {output_json}...")
    with open(output_json, 'w', encoding='utf-8') as f:
        json.dump(transcript, f, ensure_ascii=False, indent=2)
        
    print("[Fallback Transcriber] Done.")

if __name__ == "__main__":
    main()
