import os
import time
import json
import pandas as pd
from datetime import datetime
from PIL import Image
from tqdm import tqdm

try:
    from google import genai
    from google.genai import types
except ImportError:
    print("❌ Error: 'google-genai' library not found.")
    exit()

# --- 1. CONFIGURATION ---
KEY_FILE = 'ai-studio-api.key'
CACHE_FILE = 'ocr_cache.json'
MODEL_ID = "gemini-2.0-flash"

# --- 2. LOAD DATA & CACHE ---
def load_cache():
    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, 'r') as f:
            return json.load(f)
    return {}

def save_cache(cache_data):
    with open(CACHE_FILE, 'w') as f:
        json.dump(cache_data, f, indent=4)

try:
    with open(KEY_FILE, 'r') as f:
        API_KEY = f.read().strip()
except FileNotFoundError:
    print(f"❌ Error: '{KEY_FILE}' not found.")
    exit()

client = genai.Client(api_key=API_KEY)
folder_path = '.' 
cache = load_cache()

def get_image_date(path):
    try:
        img = Image.open(path)
        exif = img._getexif()
        if exif and 36867 in exif:
            return datetime.strptime(exif[36867], '%Y:%m:%d %H:%M:%S')
    except: pass
    return datetime.fromtimestamp(os.path.getctime(path))

image_files = [f for f in os.listdir(folder_path) if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
print(f"--- Found {len(image_files)} photos. ---")

# --- 3. MAIN LOOP ---
all_processed_data = []

for file in tqdm(sorted(image_files), desc="Processing"):
    full_path = os.path.join(folder_path, file)
    
    if file in cache:
        result = cache[file]
    else:
        try:
            with open(full_path, "rb") as f:
                image_bytes = f.read()
            
            response = client.models.generate_content(
                model=MODEL_ID,
                contents=[
                    "Analyze this Omron screen. Return ONLY the three numbers (Systolic, Diastolic, Pulse) separated by commas (e.g. 120,80,72). If unreadable, return 'None'.",
                    types.Part.from_bytes(data=image_bytes, mime_type="image/jpeg")
                ]
            )
            result = response.text.strip()
            cache[file] = result
            save_cache(cache)
            time.sleep(5) 
        except Exception as e:
            tqdm.write(f"  ⚠️ Error on {file}: {e}")
            continue

    if result != "None" and len(result.split(',')) == 3:
        try:
            sys, dia, pul = result.split(',')
            timestamp = get_image_date(full_path)
            date_str = timestamp.strftime('%Y-%m-%d')
            period = "Morning" if timestamp.hour < 12 else "Evening"
            
            # Store as numbers for averaging later
            all_processed_data.append({'Date': date_str, 'Metric': f'SYS {period}', 'Value': float(sys.strip())})
            all_processed_data.append({'Date': date_str, 'Metric': f'DIA {period}', 'Value': float(dia.strip())})
            all_processed_data.append({'Date': date_str, 'Metric': f'Pulse {period}', 'Value': float(pul.strip())})
        except ValueError:
            tqdm.write(f"  ⚠️ Skipping {file}: AI returned non-numeric data.")

# --- 4. EXPORT WITH AVERAGING ---
if all_processed_data:
    df = pd.DataFrame(all_processed_data)
    
    # aggfunc='mean' handles cases where multiple photos exist for one slot
    final_table = df.pivot_table(
        index='Metric', 
        columns='Date', 
        values='Value', 
        aggfunc='mean'
    ).round(1) # Round to 1 decimal place if averaged
    
    # Force the medical standard row order
    order = ['SYS Morning', 'DIA Morning', 'Pulse Morning', 
             'SYS Evening', 'DIA Evening', 'Pulse Evening']
    final_table = final_table.reindex([r for r in order if r in final_table.index])
    
    output_file = 'Blood_Pressure_Final_Report.csv'
    final_table.to_csv(output_file)
    print(f"\n✅ SUCCESS! Report saved to '{output_file}'.")
    
    # Check if we actually performed any averaging
    if len(df) > final_table.size:
        print("💡 Note: Multiple photos found for some dates. They have been averaged.")
else:
    print("\n❌ No data was extracted.")

