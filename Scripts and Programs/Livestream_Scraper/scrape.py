import os
import json
import yt_dlp
import subprocess
from youtube_transcript_api import YouTubeTranscriptApi, TranscriptsDisabled, NoTranscriptFound
from concurrent.futures import ThreadPoolExecutor, as_completed

TARGET_DATE = "20260715"
OUTPUT_DIR = "transcripts"
TRANSCRIBER_PYTHON = r"e:\Husson Esports\Documents\Valorant Green\Transcriber\venv\Scripts\python.exe"
FALLBACK_SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fallback_transcribe.py")

CHANNELS = [
    "https://www.youtube.com/@SliggyVAL/streams"
]

def fallback_transcription(vid, upload_date, channel_dir, filename):
    audio_path = os.path.join(channel_dir, f"{vid}_audio.m4a")
    
    print(f"[{vid}] No API transcript found. Downloading audio for Fast-Whisper...")
    ydl_opts = {
        'format': 'bestaudio[ext=m4a]/bestaudio',
        'outtmpl': audio_path,
        'quiet': True,
        'no_warnings': True
    }
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([f"https://www.youtube.com/watch?v={vid}"])
            
        print(f"[{vid}] Audio downloaded. Running Fast-Whisper locally...")
        subprocess.run(
            [TRANSCRIBER_PYTHON, FALLBACK_SCRIPT, audio_path, filename],
            check=True
        )
        
        # Cleanup audio
        if os.path.exists(audio_path):
            os.remove(audio_path)
            
        return f"  -> Saved Fast-Whisper transcript to {filename}"
    except subprocess.CalledProcessError as e:
        if os.path.exists(audio_path):
            os.remove(audio_path)
        return f"  -> Error running Fast-Whisper for {vid}: {e}\n{e.stderr}"
    except Exception as e:
        if os.path.exists(audio_path):
            os.remove(audio_path)
        return f"  -> Error during fallback transcription for {vid}: {e}"

def transcribe_video(vid, upload_date, channel_dir):
    filename = os.path.join(channel_dir, f"{upload_date}_{vid}.json")
    if os.path.exists(filename):
        return f"  -> Skipped {vid} (file already exists)"

    try:
        transcript_objects = YouTubeTranscriptApi().fetch(vid)
        transcript = [{"text": s.text, "start": round(s.start, 3), "duration": round(s.duration, 3)} for s in transcript_objects]
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(transcript, f, ensure_ascii=False, indent=2)
        return f"  -> Saved API transcript to {filename}"
    except (TranscriptsDisabled, NoTranscriptFound):
        return fallback_transcription(vid, upload_date, channel_dir, filename)
    except Exception as e:
        return f"  -> Error fetching API transcript for {vid}: {e}"

def get_channel_info(url):
    ydl_opts = {'extract_flat': 'in_playlist', 'quiet': True}
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False)
        channel_name = info.get('uploader') or info.get('channel') or "Unknown_Channel"
        channel_name = "".join([c for c in channel_name if c.isalpha() or c.isdigit() or c==' ']).rstrip().replace(" ", "_")
        video_ids = [entry['id'] for entry in info.get('entries', [])]
        return channel_name, video_ids

def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    tasks = []

    for channel_url in CHANNELS:
        print(f"\nFetching info for channel: {channel_url}...")
        channel_name, video_ids = get_channel_info(channel_url)
        print(f"Found {len(video_ids)} streams for {channel_name}. Identifying eligible videos...")

        channel_dir = os.path.join(OUTPUT_DIR, channel_name)
        os.makedirs(channel_dir, exist_ok=True)

        ydl_opts = {'quiet': True}
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            consecutive_old = 0
            for vid in video_ids:
                url = f"https://www.youtube.com/watch?v={vid}"
                try:
                    info = ydl.extract_info(url, download=False)
                except Exception as e:
                    print(f"Failed to fetch metadata for {vid}: {e}")
                    continue
                    
                upload_date = info.get('upload_date')
                live_status = info.get('live_status')
                
                if not upload_date:
                    continue

                if upload_date < TARGET_DATE:
                    consecutive_old += 1
                    if consecutive_old >= 3:
                        print(f"Reached cutoff date for {channel_name}. Stopping metadata fetch.")
                        break
                    continue
                else:
                    consecutive_old = 0
                    
                if live_status == 'is_live':
                    continue
                    
                # Queue valid video
                tasks.append((vid, upload_date, channel_dir))

    if not tasks:
        print("\nNo eligible videos found to transcribe.")
        return

    print(f"\nStarting sequential transcription for {len(tasks)} videos...")
    for vid, upload_date, channel_dir in tasks:
        print(f"\n--- Processing {vid} ---")
        result = transcribe_video(vid, upload_date, channel_dir)
        print(result)

if __name__ == "__main__":
    main()
