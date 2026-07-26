import os
import json
import re
import math

transcript_dir = r"E:\Husson Esports\Documents\Valorant Green\Livestream_Scraper\transcripts\FNS"
output_file = r"E:\Husson Esports\Documents\Valorant Green\Livestream_Scraper\fns_tactical_extracts_v2.txt"

# Expanded to capture FNS's colloquialisms and broader tactical terms
keywords = [
    r'\btroll', r'\bthrow', r'\bwhy did\b', r'\bwhy are\b', r'\bwhat are they\b',
    r'\bshouldn\'t\b', r'\bthey should\b', r'\bhe should\b', r'\bbad play\b', r'\bgood play\b',
    r'\bbad call\b', r'\bgood call\b', r'\blurk', r'\bspacing\b', r'\btiming\b',
    r'\bcrossfire\b', r'\btrade\b', r'\bbait\b', r'\beconomy\b', r'\beco\b', r'\bbonus\b',
    r'\bretake\b', r'\bflood\b', r'\bpost plant\b', r'\banchor\b', r'\bexec', r'\bswing',
    r'\boverpeek\b', r'\bdry peek', r'\bdiscipline\b', r'\bmacro\b', r'\bfake', r'\bcontact',
    r'\bpop\b', r'\bpush\b', r'\bhold\b', r'\brotate'
]
keyword_regex = re.compile('|'.join(keywords), re.IGNORECASE)

results = []

def format_time(seconds):
    return int(math.floor(seconds))

for filename in os.listdir(transcript_dir):
    if not filename.endswith('.json'):
        continue
    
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
            start_idx = max(0, i - 4) # Expanded context window
            end_idx = min(len(data), i + 5)
            
            context_text = " ".join([d.get('text', '') for d in data[start_idx:end_idx] if isinstance(d, dict)])
            
            if matched_blocks and (i - matched_blocks[-1]['index'] < 6):
                matched_blocks[-1]['context'] += " " + text
            else:
                matched_blocks.append({
                    'index': i,
                    'start_time': start_time,
                    'context': context_text
                })
                
    if matched_blocks:
        file_results = []
        for mb in matched_blocks:
            t = format_time(mb['start_time'])
            link = f"https://youtu.be/{video_id}?t={t}"
            # Only include blocks that are sufficiently long to provide context
            if len(mb['context']) > 80:
                # filter out generic chatter (e.g. "hold on", "hold up")
                if "hold on" in mb['context'].lower() and len(mb['context']) < 100:
                    continue
                file_results.append(f"[{link}] : {mb['context']}")
        
        if file_results:
            results.append(f"\n\n--- MATCHES IN {filename} ---")
            results.extend(file_results)

with open(output_file, 'w', encoding='utf-8') as f:
    f.write("\n".join(results))

print(f"Extracted blocks to {output_file}")
