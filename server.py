import re
import os
import json
import asyncio
from typing import List, Optional, Dict, Any
from fastapi import FastAPI, HTTPException, Query, BackgroundTasks
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import requests
from youtube_transcript_api import YouTubeTranscriptApi
from deep_translator import GoogleTranslator

app = FastAPI(title="ShadowTube API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

CACHE_DIR = os.path.join(os.path.dirname(__file__), "data", "cache")
os.makedirs(CACHE_DIR, exist_ok=True)

# In-Memory Cache for 0ms latency
MEM_CACHE: Dict[str, Any] = {}

# Load all cached files into memory on startup
for fname in os.listdir(CACHE_DIR):
    if fname.endswith(".json"):
        try:
            with open(os.path.join(CACHE_DIR, fname), "r", encoding="utf-8") as f:
                key = fname.replace(".json", "")
                MEM_CACHE[key] = json.load(f)
        except Exception:
            pass

CURATED_VIDEOS = [
    {
        "id": "UF8uR6Z6KLc",
        "title": "Steve Jobs' 2005 Stanford Commencement Address",
        "category": "Inspirational & Tech",
        "category_fa": "انگیزشی و فناوری",
        "level": "Intermediate",
        "level_fa": "متوسط (B1-B2)",
        "duration_text": "15:04",
        "accent": "American",
        "description": "Stay Hungry. Stay Foolish. One of the most famous speeches in history with clear American pronunciation."
    },
    {
        "id": "d0NHOpeczUU",
        "title": "Try something new for 30 days | Matt Cutts",
        "category": "Short TED Talk",
        "category_fa": "سخنرانی کوتاه تد",
        "level": "Beginner / Pre-Int",
        "level_fa": "مبتدی تا متوسط (A2-B1)",
        "duration_text": "3:27",
        "accent": "American",
        "description": "A very short, clear, and fun 3-minute talk about setting small habits. Ideal for beginner shadowing!"
    },
    {
        "id": "qp0HIF3SfI4",
        "title": "How great leaders inspire action | Simon Sinek",
        "category": "Leadership & Business",
        "category_fa": "مدیریت و کسب‌وکار",
        "level": "Intermediate",
        "level_fa": "متوسط (B1-B2)",
        "duration_text": "18:04",
        "accent": "American",
        "description": "Start with Why. Powerful speech with great vocabulary for professional and business English."
    },
    {
        "id": "JyECrGp-Sw8",
        "title": "What If We Detonated All Nuclear Bombs at Once? | Kurzgesagt",
        "category": "Science & Animation",
        "category_fa": "علمی و انیمیشن",
        "level": "Intermediate / Advanced",
        "level_fa": "متوسط تا پیشرفته (B2-C1)",
        "duration_text": "11:07",
        "accent": "British",
        "description": "Crisp British narration with fascinating scientific concepts and vocabulary."
    },
    {
        "id": "arj7oStGLkU",
        "title": "Inside the mind of a master procrastinator | Tim Urban",
        "category": "Humor & Psychology",
        "category_fa": "روانشناسی و طنز",
        "level": "Intermediate",
        "level_fa": "متوسط (B2)",
        "duration_text": "14:03",
        "accent": "American",
        "description": "Hilarious and relatable talk about procrastination with natural everyday conversational rhythm."
    },
    {
        "id": "8jPQjjsBbIc",
        "title": "How to speak so that people want to listen | Julian Treasure",
        "category": "Communication Skills",
        "category_fa": "مهارت‌های سخنوری",
        "level": "Intermediate / Advanced",
        "level_fa": "متوسط به بالا (B2-C1)",
        "duration_text": "9:58",
        "accent": "British",
        "description": "Julian Treasure demonstrates vocal exercises, cadence, and how to speak with power and clarity."
    },
    {
        "id": "z-IR48Mb3W0",
        "title": "What is depression? | Helen M. Farrell (TED-Ed)",
        "category": "Health & TED-Ed",
        "category_fa": "سلامت و آموزش",
        "level": "Intermediate",
        "level_fa": "متوسط (B1-B2)",
        "duration_text": "4:28",
        "accent": "American",
        "description": "Clear medical/psychological vocabulary with steady, articulate narration."
    }
]

def extract_youtube_id(url_or_id: str) -> Optional[str]:
    if not url_or_id:
        return None
    url_or_id = url_or_id.strip()
    if re.match(r'^[a-zA-Z0-9_-]{11}$', url_or_id):
        return url_or_id
    patterns = [
        r'(?:v=|\/v\/|embed\/|shorts\/|youtu\.be\/|\/e\/|watch\?v=|\&v=)([a-zA-Z0-9_-]{11})',
        r'youtube\.com\/live\/([a-zA-Z0-9_-]{11})'
    ]
    for pattern in patterns:
        match = re.search(pattern, url_or_id)
        if match:
            return match.group(1)
    return None

def smart_group_sentences(snippets: List[Dict[str, Any]], max_pause: float = 1.6, max_words: int = 16) -> List[Dict[str, Any]]:
    sentences = []
    curr = None
    
    for item in snippets:
        text = item['text'].replace('\n', ' ').strip()
        if not text:
            continue
        start = float(item['start'])
        duration = float(item['duration'])
        end = round(start + duration, 2)
        
        if curr is None:
            curr = {
                'id': 1,
                'start': round(start, 2),
                'end': end,
                'duration': round(duration, 2),
                'text': text,
                'persian': ''
            }
            continue
        
        pause = start - curr['end']
        curr_words = len(curr['text'].split())
        ends_with_punct = bool(re.search(r'[.!?]$', curr['text'].strip()))
        
        if not ends_with_punct and pause < max_pause and (curr_words + len(text.split())) <= max_words:
            curr['text'] += ' ' + text
            curr['end'] = end
            curr['duration'] = round(curr['end'] - curr['start'], 2)
        else:
            curr['id'] = len(sentences) + 1
            sentences.append(curr)
            curr = {
                'id': len(sentences) + 2,
                'start': round(start, 2),
                'end': end,
                'duration': round(duration, 2),
                'text': text,
                'persian': ''
            }
            
    if curr:
        curr['id'] = len(sentences) + 1
        sentences.append(curr)
        
    return sentences

def batch_translate_fast(sentences: List[Dict[str, Any]], chunk_size: int = 15) -> List[Dict[str, Any]]:
    translator = GoogleTranslator(source='en', target='fa')
    
    for i in range(0, len(sentences), chunk_size):
        chunk = sentences[i:i+chunk_size]
        texts = [s['text'] for s in chunk]
        combined = '\n---SPLIT---\n'.join(texts)
        try:
            res = translator.translate(combined)
            parts = res.split('---SPLIT---')
            if len(parts) == len(chunk):
                for s, trans in zip(chunk, parts):
                    s['persian'] = trans.strip()
            else:
                for s in chunk:
                    try:
                        s['persian'] = translator.translate(s['text'])
                    except Exception:
                        s['persian'] = ''
        except Exception:
            for s in chunk:
                try:
                    s['persian'] = translator.translate(s['text'])
                except Exception:
                    s['persian'] = ''
    return sentences

@app.get("/api/curated")
async def get_curated_videos():
    return CURATED_VIDEOS

@app.get("/api/video-info")
async def get_video_info(v: str = Query(..., description="YouTube URL or Video ID")):
    video_id = extract_youtube_id(v)
    if not video_id:
        raise HTTPException(status_code=400, detail="لینک یا شناسه یوتیوب نامعتبر است.")
    
    # Check curated list first for instantaneous response
    for cv in CURATED_VIDEOS:
        if cv["id"] == video_id:
            return {
                "videoId": video_id,
                "title": cv["title"],
                "author": cv.get("category_fa", "YouTube"),
                "thumbnail": f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg",
                "url": f"https://www.youtube.com/watch?v={video_id}"
            }
    
    title = f"ویدیوی یوتیوب ({video_id})"
    author = "YouTube"
    thumbnail = f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg"
    
    try:
        r = requests.get(f"https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={video_id}&format=json", timeout=2)
        if r.status_code == 200:
            data = r.json()
            title = data.get("title", title)
            author = data.get("author_name", author)
            thumbnail = data.get("thumbnail_url", thumbnail)
    except Exception:
        pass
        
    return {
        "videoId": video_id,
        "title": title,
        "author": author,
        "thumbnail": thumbnail,
        "url": f"https://www.youtube.com/watch?v={video_id}"
    }

@app.get("/api/transcript")
async def get_transcript(
    v: str = Query(..., description="YouTube URL or Video ID"),
    translate: bool = Query(True, description="Whether to include Persian translation"),
    group: bool = Query(True, description="Smart sentence grouping")
):
    video_id = extract_youtube_id(v)
    if not video_id:
        raise HTTPException(status_code=400, detail="شناسه یا لینک یوتیوب نامعتبر است.")
    
    cache_key = f"{video_id}_{'grouped' if group else 'raw'}_{'fa' if translate else 'en'}"
    if cache_key in MEM_CACHE:
        return MEM_CACHE[cache_key]

    cache_file = os.path.join(CACHE_DIR, f"{cache_key}.json")
    if os.path.exists(cache_file):
        try:
            with open(cache_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                MEM_CACHE[cache_key] = data
                return data
        except Exception:
            pass

    # Fetch live from YouTube
    ytt = YouTubeTranscriptApi()
    raw_snippets = []
    language_used = "en"
    is_generated = False
    
    try:
        t_list = ytt.list(video_id)
        transcript_obj = None
        
        try:
            transcript_obj = t_list.find_manually_created_transcript(['en', 'en-US', 'en-GB', 'en-CA', 'en-AU'])
        except Exception:
            try:
                transcript_obj = t_list.find_generated_transcript(['en', 'en-US', 'en-GB', 'en-CA', 'en-AU'])
            except Exception:
                for t in t_list:
                    transcript_obj = t
                    break
        
        if transcript_obj:
            language_used = transcript_obj.language_code
            is_generated = transcript_obj.is_generated
            fetched = transcript_obj.fetch()
            raw_snippets = [
                {
                    'start': round(s.start, 2),
                    'duration': round(s.duration, 2),
                    'end': round(s.start + s.duration, 2),
                    'text': s.text.replace('\n', ' ').strip()
                }
                for s in fetched.snippets
                if s.text.strip()
            ]
    except Exception as e:
        raise HTTPException(
            status_code=404,
            detail=f"زیرنویس انگلیسی برای این ویدیو پیدا نشد. شما می‌توانید با دکمه «زیرنویس دستی» متن را وارد کنید."
        )

    if not raw_snippets:
        raise HTTPException(status_code=404, detail="متن زیرنویسی برای این ویدیو یافت نشد.")

    if group:
        sentences = smart_group_sentences(raw_snippets)
    else:
        sentences = [
            {
                'id': idx + 1,
                'start': s['start'],
                'end': s['end'],
                'duration': s['duration'],
                'text': s['text'],
                'persian': ''
            }
            for idx, s in enumerate(raw_snippets)
        ]

    if translate:
        sentences = batch_translate_fast(sentences)

    response_data = {
        "videoId": video_id,
        "language": language_used,
        "isGenerated": is_generated,
        "totalSentences": len(sentences),
        "sentences": sentences
    }

    MEM_CACHE[cache_key] = response_data
    try:
        with open(cache_file, "w", encoding="utf-8") as f:
            json.dump(response_data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

    return response_data

@app.get("/api/dictionary")
async def dictionary_lookup(word: str = Query(..., description="English word")):
    clean_word = word.strip().lower()
    clean_word = re.sub(r'[^a-zA-Z\-\']', '', clean_word)
    if not clean_word:
        raise HTTPException(status_code=400, detail="کلمه نامعتبر است")

    cache_key = f"dict_{clean_word}"
    if cache_key in MEM_CACHE:
        return MEM_CACHE[cache_key]

    result = {
        "word": clean_word,
        "phonetic": "",
        "audio": "",
        "meanings": [],
        "persian": ""
    }

    try:
        r = requests.get(f"https://api.dictionaryapi.dev/api/v2/entries/en/{clean_word}", timeout=2.5)
        if r.status_code == 200:
            data = r.json()
            if isinstance(data, list) and len(data) > 0:
                first = data[0]
                result["phonetic"] = first.get("phonetic") or ""
                
                for ph in first.get("phonetics", []):
                    if not result["phonetic"] and ph.get("text"):
                        result["phonetic"] = ph.get("text")
                    if not result["audio"] and ph.get("audio"):
                        result["audio"] = ph.get("audio")
                        
                for m in first.get("meanings", [])[:3]:
                    part = m.get("partOfSpeech", "")
                    defs = []
                    for d in m.get("definitions", [])[:2]:
                        defs.append({
                            "definition": d.get("definition", ""),
                            "example": d.get("example", "")
                        })
                    result["meanings"].append({
                        "partOfSpeech": part,
                        "definitions": defs
                    })
    except Exception:
        pass

    try:
        result["persian"] = GoogleTranslator(source='en', target='fa').translate(clean_word)
    except Exception:
        result["persian"] = ""

    MEM_CACHE[cache_key] = result
    return result

class CustomTranscriptRequest(BaseModel):
    videoId: str
    srtContent: str

@app.post("/api/custom-transcript")
async def parse_custom_transcript(req: CustomTranscriptRequest):
    content = req.srtContent.strip()
    if not content:
        raise HTTPException(status_code=400, detail="محتوای زیرنویس خالی است.")
        
    sentences = []
    srt_blocks = re.split(r'\n\s*\n', content)
    is_srt = False
    
    for block in srt_blocks:
        lines = [l.strip() for l in block.split('\n') if l.strip()]
        if len(lines) >= 2:
            time_match = re.search(r'(\d{2}):(\d{2}):(\d{2})[,.](\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2})[,.](\d{3})', lines[1] if len(lines) > 1 and '-->' in lines[1] else (lines[0] if '-->' in lines[0] else ''))
            if time_match:
                is_srt = True
                h1, m1, s1, ms1, h2, m2, s2, ms2 = map(int, time_match.groups())
                start_sec = round(h1 * 3600 + m1 * 60 + s1 + ms1 / 1000.0, 2)
                end_sec = round(h2 * 3600 + m2 * 60 + s2 + ms2 / 1000.0, 2)
                duration = round(end_sec - start_sec, 2)
                text_lines = lines[2:] if '-->' in lines[1] else lines[1:]
                text = ' '.join(text_lines).strip()
                if text:
                    sentences.append({
                        'id': len(sentences) + 1,
                        'start': start_sec,
                        'end': end_sec,
                        'duration': duration,
                        'text': text,
                        'persian': ''
                    })
                    
    if not is_srt or len(sentences) == 0:
        lines = [l.strip() for l in content.split('\n') if l.strip()]
        for idx, line in enumerate(lines):
            start_sec = idx * 4.0
            duration = 4.0
            end_sec = start_sec + duration
            sentences.append({
                'id': idx + 1,
                'start': start_sec,
                'end': end_sec,
                'duration': duration,
                'text': line,
                'persian': ''
            })

    sentences = batch_translate_fast(sentences)

    return {
        "videoId": req.videoId,
        "language": "en",
        "isGenerated": False,
        "totalSentences": len(sentences),
        "sentences": sentences
    }

app.mount("/static", StaticFiles(directory=os.path.join(os.path.dirname(__file__), "static")), name="static")

@app.get("/")
async def serve_index():
    index_path = os.path.join(os.path.dirname(__file__), "static", "index.html")
    return FileResponse(index_path)
