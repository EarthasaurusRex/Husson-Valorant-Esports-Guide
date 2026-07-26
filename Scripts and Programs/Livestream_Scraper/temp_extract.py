import os
import json
import re

transcript_dir = r"E:\Husson Esports\Documents\Valorant Green\Livestream_Scraper\transcripts\Sliggy"
output_file = r"E:\Husson Esports\Documents\Valorant Green\Livestream_Scraper\sliggy_tactical_extracts.txt"

keywords = [
    r'\bshould have\b', r'\bmistake\b', r'\bexecute\b', r'\bdefault\b',
    r'\brotate\b', r'\bspacing\b', r'\btiming\b', r'\bigl\b', r'\bmacro\b',
    r'\bpost plant\b', r'\bretake\b', r'\bfake\b', r'\bcontact\b', r'\bpop\b',
    r'\bthrow\b', r'\boverpeek\b', r'\bpeek\b', r'\bpush\b', r'\bcrossfire\b'
]
keyword_regex = re.compile('|'.join(keywords), re.IGNORECASE)

results = []

def extract_text(data):
    if isinstance(data, list):
        return [extract_text(item) for item in data]
    elif isinstance(data, dict):
        if 'text' in data:
            return data['text']
        else:
            # try to find any string value
            return " ".join([str(v) for v in data.values() if isinstance(v, str)])
    elif isinstance(data, str):
        return data
    return ""

def flatten(nested_list):
    flat = []
    for item in nested_list:
        if isinstance(item, list):
            flat.extend(flatten(item))
        elif isinstance(item, str) and item.strip():
            flat.append(item.strip())
    return flat

if os.path.exists(transcript_dir):
    for filename in os.listdir(transcript_dir):
        if not filename.endswith('.json'):
            continue
        filepath = os.path.join(transcript_dir, filename)
        with open(filepath, 'r', encoding='utf-8') as f:
            try:
                data = json.load(f)
            except json.JSONDecodeError:
                continue
                
        raw_texts = extract_text(data)
        if isinstance(raw_texts, str):
            lines = raw_texts.split('\n')
        elif isinstance(raw_texts, list):
            lines = flatten(raw_texts)
        else:
            continue
            
        # Find keyword matches and grab context windows
        window_size = 5
        matched_indices = set()
        
        for i, line in enumerate(lines):
            if keyword_regex.search(line):
                for j in range(max(0, i - window_size), min(len(lines), i + window_size + 1)):
                    matched_indices.add(j)
                    
        # Group contiguous indices
        sorted_indices = sorted(list(matched_indices))
        if not sorted_indices:
            continue
            
        blocks = []
        current_block = [sorted_indices[0]]
        
        for idx in sorted_indices[1:]:
            if idx == current_block[-1] + 1:
                current_block.append(idx)
            else:
                blocks.append(current_block)
                current_block = [idx]
        blocks.append(current_block)
        
        # Save blocks
        if blocks:
            results.append(f"\n\n--- MATCHES IN {filename} ---")
            for block in blocks:
                text_block = " ".join([lines[idx] for idx in block])
                # filter out too short or obviously not useful blocks
                if len(text_block) > 50:
                    results.append(text_block)
                    results.append("...")

    with open(output_file, 'w', encoding='utf-8') as f:
        f.write("\n".join(results))

    print(f"Extracted {len(results)} blocks to {output_file}")
else:
    print("Sliggy transcript directory not found.")
