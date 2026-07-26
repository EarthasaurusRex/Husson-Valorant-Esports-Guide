import os
import json
import re
import math

transcript_dir = r"E:\Husson Esports\Documents\Valorant Green\Livestream_Scraper\transcripts\FNS"
output_file = r"E:\Husson Esports\Documents\Valorant Green\Livestream_Scraper\fns_tactical_extracts_timed.txt"

keywords = [
    r'\bshould have\b', r'\bmistake\b', r'\bexecute\b', r'\bdefault\b',
    r'\brotate\b', r'\bspacing\b', r'\btiming\b', r'\bigl\b', r'\bmacro\b',
    r'\bpost plant\b', r'\bretake\b', r'\bfake\b', r'\bcontact\b', r'\bpop\b',
    r'\bthrow\b', r'\boverpeek\b', r'\bpeek\b', r'\bpush\b', r'\bcrossfire\b'
]
keyword_regex = re.compile('|'.join(keywords), re.IGNORECASE)

results = []

def format_time(seconds):
    return int(math.floor(seconds))

for filename in os.listdir(transcript_dir):
    if not filename.endswith('.json'):
        continue
    
    # Extract video ID from filename, e.g., 20260717_LckjgkNgIzs.json -> LckjgkNgIzs
    video_id = ""
    parts = filename.replace('.json', '').split('_')
    if len(parts) >= 2:
        video_id = parts[1]
        
    filepath = os.path.join(transcript_dir, filename)
    with open(filepath, 'r', encoding='utf-8') as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError:
            continue
            
    # Assuming data is a list of dicts: [{"text": "...", "start": 12.3}, ...]
    if not isinstance(data, list):
        continue
        
    matched_blocks = []
    
    for i, item in enumerate(data):
        if not isinstance(item, dict) or 'text' not in item:
            continue
            
        text = item['text']
        start_time = item.get('start', 0)
        
        if keyword_regex.search(text):
            # grab context
            start_idx = max(0, i - 3)
            end_idx = min(len(data), i + 4)
            
            context_text = " ".join([d.get('text', '') for d in data[start_idx:end_idx] if isinstance(d, dict)])
            
            # dedup very similar contiguous matches
            if matched_blocks and (i - matched_blocks[-1]['index'] < 5):
                matched_blocks[-1]['context'] += " " + text
            else:
                matched_blocks.append({
                    'index': i,
                    'start_time': start_time,
                    'context': context_text
                })
                
    if matched_blocks:
        results.append(f"\n\n--- MATCHES IN {filename} ---")
        for mb in matched_blocks:
            t = format_time(mb['start_time'])
            link = f"https://youtu.be/{video_id}?t={t}"
            # Only include blocks that have some length
            if len(mb['context']) > 50:
                results.append(f"[{link}] : {mb['context']}")

with open(output_file, 'w', encoding='utf-8') as f:
    f.write("\n".join(results))

print(f"Extracted {len(results)} blocks to {output_file}")
