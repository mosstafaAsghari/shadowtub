import json, os

cache_dir = "app/data/cache"
embedded_db = {}
for f in os.listdir(cache_dir):
    if f.endswith("_grouped_fa.json"):
        vid = f.replace("_grouped_fa.json", "")
        with open(os.path.join(cache_dir, f), "r", encoding="utf-8") as fp:
            embedded_db[vid] = json.load(fp)

app_js_template = """/**
 * ShadowTube - Universal Hybrid Shadowing Engine
 */

// Embedded Database for 100% Offline / Local file:// & content:// compatibility
const EMBEDDED_VIDEOS = __EMBEDDED_DB__;

// Helper: Extract Video ID from any YouTube URL
function extractYouTubeId(urlOrId) {
  if (!urlOrId) return '';
  urlOrId = urlOrId.trim();
  if (/^[a-zA-Z0-9_-]{11}$/.test(urlOrId)) return urlOrId;
  const patterns = [
    /(?:v=|\\/v\\/|embed\\/|shorts\\/|youtu\\.be\\/|\\/e\\/|watch\\?v=|\\&v=)([a-zA-Z0-9_-]{11})/,
    /youtube\\.com\\/live\\/([a-zA-Z0-9_-]{11})/
  ];
  for (const p of patterns) {
    const m = urlOrId.match(p);
    if (m && m[1]) return m[1];
  }
  return '';
}

// Global State
const state = {
  player: null,
  playerReady: false,
  videoId: 'lH-INWE9t6I', // Set to user's requested video by default
  videoTitle: 'Living Alone vlog | 5am grocery shop, new monitor, meeting neighbours',
  videoAuthor: 'Daily English Vlog',
  sentences: (EMBEDDED_VIDEOS['lH-INWE9t6I'] && EMBEDDED_VIDEOS['lH-INWE9t6I'].sentences) || (EMBEDDED_VIDEOS['UF8uR6Z6KLc'] && EMBEDDED_VIDEOS['UF8uR6Z6KLc'].sentences) || [],
  currentIndex: 0,
  isTracking: true,
  autoScroll: true,
  subtitleMode: 'dual',
  playbackSpeed: 1.0,
  loopCountLimit: 0,
  currentLoopCount: 0,
  pauseDelay: 2,
  isLoopPausing: false,
  
  // Recording
  mediaRecorder: null,
  audioChunks: [],
  audioStream: null,
  audioContext: null,
  analyser: null,
  isRecording: false,
  recordedAudios: {},
  
  // Speech Recognition
  recognition: null,
  isRecognizing: false,
  
  // Storage & Stats
  wordbook: JSON.parse(localStorage.getItem('shadowtube_wordbook') || '[]'),
  completedSentences: new Set(JSON.parse(localStorage.getItem('shadowtube_completed') || '[]')),
  stats: JSON.parse(localStorage.getItem('shadowtube_stats') || '{"practiced":0,"totalScore":0,"attempts":0}'),
  sessionSeconds: 0,
  flashcardIndex: 0,
  flashcardFlipped: false,
};

// Session Timer
setInterval(() => {
  state.sessionSeconds++;
  const m = String(Math.floor(state.sessionSeconds / 60)).padStart(2, '0');
  const s = String(state.sessionSeconds % 60).padStart(2, '0');
  const timerEl = document.getElementById('stat-timer');
  if (timerEl) timerEl.textContent = `${m}:${s}`;
}, 1000);

document.addEventListener('DOMContentLoaded', () => {
  initUI();
  initSpeechRecognition();
  updateStatsUI();
  updateWordbookBadge();
  
  // Set initial video input value to user's requested URL
  const urlInput = document.getElementById('yt-url-input');
  if (urlInput) urlInput.value = 'https://youtu.be/lH-INWE9t6I?si=TleqrYoiQq8oe0tq';
  
  // Render initial sentences immediately (0ms)
  loadVideoData(state.videoId);
  
  // Init Player
  initYouTubePlayer(state.videoId);
  
  document.getElementById('yt-form').addEventListener('submit', (e) => {
    e.preventDefault();
    const input = document.getElementById('yt-url-input').value.trim();
    if (input) loadNewVideo(input);
  });
});

// YouTube Player Initializer with fallback for content:// and file://
function initYouTubePlayer(videoId) {
  const container = document.getElementById('youtube-player');
  if (!container) return;

  // On mobile local files (content:// or file://), iframe with embed URL is the most reliable
  const isLocalFile = window.location.protocol !== 'http:' && window.location.protocol !== 'https:';
  
  container.innerHTML = `
    <iframe 
      id="yt-iframe"
      class="w-full h-full border-0"
      src="https://www.youtube-nocookie.com/embed/${videoId}?enablejsapi=1&playsinline=1&rel=0" 
      allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" 
      allowfullscreen>
    </iframe>
  `;

  // Try attaching YT.Player API if available
  if (typeof YT !== 'undefined' && YT.Player) {
    try {
      state.player = new YT.Player('yt-iframe', {
        events: {
          onReady: onPlayerReady,
          onStateChange: onPlayerStateChange,
        }
      });
    } catch (e) {
      console.log('Iframe created with fallback mode');
    }
  } else {
    window.onYouTubeIframeAPIReady = function() {
      try {
        state.player = new YT.Player('yt-iframe', {
          events: {
            onReady: onPlayerReady,
            onStateChange: onPlayerStateChange,
          }
        });
      } catch (e) {}
    };
  }
}

function onPlayerReady() {
  state.playerReady = true;
  startPlaybackSyncLoop();
}

function onPlayerStateChange(event) {
  if (event.data === (window.YT ? YT.PlayerState.PLAYING : 1)) {
    state.isTracking = true;
  }
}

// Playback Sync Engine
let syncInterval = null;
function startPlaybackSyncLoop() {
  if (syncInterval) clearInterval(syncInterval);
  syncInterval = setInterval(() => {
    if (!state.player || !state.sentences.length) return;
    
    let currentTime = 0;
    try {
      if (state.player.getCurrentTime) {
        currentTime = state.player.getCurrentTime();
      }
    } catch (e) {
      return;
    }
    
    if (currentTime <= 0) return;
    
    const curr = state.sentences[state.currentIndex];
    
    // Auto-Loop handler
    if (curr && state.loopCountLimit > 0 && !state.isLoopPausing) {
      if (currentTime >= curr.end) {
        if (state.currentLoopCount < state.loopCountLimit) {
          state.currentLoopCount++;
          state.isLoopPausing = true;
          try { state.player.pauseVideo(); } catch (e) {}
          
          let pauseTime = state.pauseDelay === 'auto' ? Math.max(1.5, curr.duration) : parseFloat(state.pauseDelay);
          showToast(`مکث گفتاری (${pauseTime}s) - نوبت شماست تکرار کنید! 🎙️`, 'info');
          
          setTimeout(() => {
            state.isLoopPausing = false;
            if (state.player && state.player.seekTo) {
              try {
                state.player.seekTo(curr.start, true);
                state.player.playVideo();
              } catch (e) {}
            }
          }, pauseTime * 1000);
          return;
        } else {
          state.currentLoopCount = 0;
        }
      }
    }
    
    if (!state.isLoopPausing) {
      const activeIdx = state.sentences.findIndex(s => currentTime >= s.start && currentTime < s.end);
      if (activeIdx !== -1 && activeIdx !== state.currentIndex) {
        setActiveSentenceIndex(activeIdx, false);
      }
    }
  }, 150);
}

// Load Video & Transcript
async function loadNewVideo(urlOrId) {
  const vid = extractYouTubeId(urlOrId);
  if (!vid) {
    showToast('لینک یا شناسه یوتیوب نامعتبر است.', 'error');
    return;
  }
  
  state.videoId = vid;
  initYouTubePlayer(vid);
  loadVideoData(vid);
}

async function loadVideoData(vid) {
  // 1. Check embedded offline database first (0ms)
  if (EMBEDDED_VIDEOS[vid]) {
    const data = EMBEDDED_VIDEOS[vid];
    state.sentences = data.sentences || [];
    state.currentIndex = 0;
    
    document.getElementById('video-title').textContent = data.title || `ویدیوی یوتیوب (${vid})`;
    document.getElementById('video-title').title = data.title || '';
    
    renderTranscriptList();
    if (state.sentences.length > 0) {
      setActiveSentenceIndex(0, false);
    }
    showToast('جملات و زیرنویس با موفقیت بارگذاری شد! ✨', 'success');
    return;
  }
  
  // 2. If running with active backend server, fetch from API
  try {
    const infoRes = await fetch(`/api/video-info?v=${vid}`);
    if (infoRes.ok) {
      const info = await infoRes.json();
      document.getElementById('video-title').textContent = info.title;
      document.getElementById('video-title').title = info.title;
      document.getElementById('video-author').textContent = `کانال: ${info.author}`;
    }
    
    const transRes = await fetch(`/api/transcript?v=${vid}&group=true&translate=true`);
    if (transRes.ok) {
      const transData = await transRes.json();
      state.sentences = transData.sentences || [];
      state.currentIndex = 0;
      renderTranscriptList();
      if (state.sentences.length > 0) {
        setActiveSentenceIndex(0, false);
      }
      showToast('زیرنویس و ترجمه هوشمند آماده شد!', 'success');
      return;
    }
  } catch (e) {}

  // 3. Fallback for custom video without cached subtitles
  showToast('برای این ویدیوی جدید، می‌توانید با دکمه «زیرنویس دستی» متن را وارد کنید.', 'info');
  document.getElementById('custom-srt-modal').classList.remove('hidden');
}

// UI Initialization
function initUI() {
  document.getElementById('btn-replay-sentence').addEventListener('click', replayCurrentSentence);
  document.getElementById('btn-prev-sentence').addEventListener('click', prevSentence);
  document.getElementById('btn-next-sentence').addEventListener('click', nextSentence);
  
  document.getElementById('speed-select').addEventListener('change', (e) => {
    const speed = parseFloat(e.target.value);
    state.playbackSpeed = speed;
    if (state.player && state.player.setPlaybackRate) {
      try { state.player.setPlaybackRate(speed); } catch (e) {}
    }
  });
  
  document.getElementById('loop-count-select').addEventListener('change', (e) => {
    state.loopCountLimit = parseInt(e.target.value);
    state.currentLoopCount = 0;
  });
  
  document.getElementById('pause-delay-select').addEventListener('change', (e) => {
    state.pauseDelay = e.target.value;
  });
  
  document.querySelectorAll('.sub-mode-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('.sub-mode-btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      state.subtitleMode = btn.dataset.mode;
      updateSubtitleVisibility();
    });
  });
  
  document.querySelectorAll('.step-pill').forEach(btn => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('.step-pill').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      handleStepSelection(parseInt(btn.dataset.step));
    });
  });
  
  document.getElementById('btn-mark-completed').addEventListener('click', toggleSentenceCompleted);
  
  document.getElementById('btn-toggle-autoscroll').addEventListener('click', () => {
    state.autoScroll = !state.autoScroll;
    const icon = document.getElementById('autoscroll-icon');
    if (state.autoScroll) {
      icon.className = 'fa-solid fa-lock text-teal-400 text-[10px]';
      showToast('پیمایش خودکار فعال شد', 'info');
    } else {
      icon.className = 'fa-solid fa-lock-open text-slate-500 text-[10px]';
      showToast('پیمایش خودکار غیرفعال شد', 'info');
    }
  });
  
  document.getElementById('transcript-search-input').addEventListener('input', (e) => {
    filterTranscript(e.target.value.toLowerCase().trim());
  });
  
  document.querySelectorAll('input[name="transcript-group-mode"]').forEach(radio => {
    radio.addEventListener('change', (e) => {
      loadVideoData(state.videoId);
    });
  });
  
  setupModal('btn-open-install', 'install-modal', 'btn-close-install');
  setupModal('btn-open-curated', 'curated-modal', 'btn-close-curated', loadCuratedVideos);
  setupModal('btn-open-wordbook', 'wordbook-modal', 'btn-close-wordbook', renderWordbookList);
  setupModal('btn-open-guide', 'guide-modal', 'btn-close-guide');
  setupModal('btn-open-shortcuts', 'shortcuts-modal', 'btn-close-shortcuts');
  setupModal('btn-custom-srt', 'custom-srt-modal', 'btn-close-custom-srt');
  setupModal(null, 'dict-modal', 'btn-close-dict');
  
  document.getElementById('btn-apply-custom-srt').addEventListener('click', applyCustomSRT);
  
  document.getElementById('tab-wordbook-list').addEventListener('click', () => {
    document.getElementById('tab-wordbook-list').classList.add('active');
    document.getElementById('tab-wordbook-flashcards').classList.remove('active');
    document.getElementById('wordbook-list-view').classList.remove('hidden');
    document.getElementById('wordbook-quiz-view').classList.add('hidden');
    renderWordbookList();
  });
  
  document.getElementById('tab-wordbook-flashcards').addEventListener('click', () => {
    document.getElementById('tab-wordbook-flashcards').classList.add('active');
    document.getElementById('tab-wordbook-list').classList.remove('active');
    document.getElementById('wordbook-quiz-view').classList.remove('hidden');
    document.getElementById('wordbook-list-view').classList.add('hidden');
    initFlashcardQuiz();
  });
  
  document.getElementById('flashcard-box').addEventListener('click', flipFlashcard);
  document.getElementById('btn-fc-next').addEventListener('click', nextFlashcard);
  document.getElementById('btn-fc-prev').addEventListener('click', prevFlashcard);
  document.getElementById('btn-fc-speak').addEventListener('click', () => {
    const word = state.wordbook[state.flashcardIndex]?.word;
    if (word) speakText(word);
  });
  
  document.getElementById('btn-export-words').addEventListener('click', exportWordbookCSV);
  document.getElementById('btn-clear-words').addEventListener('click', clearWordbook);
  
  document.getElementById('btn-record-voice').addEventListener('click', toggleVoiceRecording);
  document.getElementById('btn-play-user-recording').addEventListener('click', playUserRecording);
  document.getElementById('btn-play-side-by-side').addEventListener('click', playSideBySide);
  document.getElementById('btn-download-recording').addEventListener('click', downloadRecording);
  
  document.addEventListener('keydown', handleKeyboardShortcuts);
}

function handleStepSelection(step) {
  if (step === 1) {
    setSubtitleMode('dual');
    replayCurrentSentence();
  } else if (step === 2) {
    setSubtitleMode('en');
    replayCurrentSentence();
  } else if (step === 3) {
    setSubtitleMode('blur');
    replayCurrentSentence();
  } else if (step === 4) {
    toggleVoiceRecording();
  }
}

function setSubtitleMode(mode) {
  state.subtitleMode = mode;
  document.querySelectorAll('.sub-mode-btn').forEach(b => {
    b.classList.toggle('active', b.dataset.mode === mode);
  });
  updateSubtitleVisibility();
}

function updateSubtitleVisibility() {
  const enEl = document.getElementById('active-en-container');
  const faEl = document.getElementById('active-fa-container');
  if (!enEl || !faEl) return;
  
  if (state.subtitleMode === 'dual') {
    enEl.classList.remove('blur-active-text', 'hidden');
    faEl.classList.remove('hidden');
  } else if (state.subtitleMode === 'en') {
    enEl.classList.remove('blur-active-text', 'hidden');
    faEl.classList.add('hidden');
  } else if (state.subtitleMode === 'fa') {
    enEl.classList.add('hidden');
    faEl.classList.remove('hidden');
  } else if (state.subtitleMode === 'blur') {
    enEl.classList.remove('hidden');
    enEl.classList.add('blur-active-text');
    faEl.classList.add('hidden');
  }
}

// Active Sentence Handling - FIXED LTR RENDERING
function setActiveSentenceIndex(index, seekVideo = true) {
  if (index < 0 || index >= state.sentences.length) return;
  state.currentIndex = index;
  state.currentLoopCount = 0;
  
  const s = state.sentences[index];
  
  document.getElementById('active-sentence-num').textContent = index + 1;
  document.getElementById('total-sentence-num').textContent = state.sentences.length;
  document.getElementById('active-time-text').textContent = `${formatTime(s.start)} - ${formatTime(s.end)}`;
  
  const enContainer = document.getElementById('active-en-container');
  enContainer.innerHTML = '';
  enContainer.setAttribute('dir', 'ltr');
  
  const words = s.text.split(/\\s+/);
  words.forEach(w => {
    const span = document.createElement('span');
    span.className = 'interactive-word';
    span.textContent = w;
    span.setAttribute('dir', 'ltr');
    span.addEventListener('click', () => openDictionaryModal(w));
    enContainer.appendChild(span);
  });
  
  const faContainer = document.getElementById('active-fa-container');
  faContainer.textContent = s.persian || '';
  
  updateSubtitleVisibility();
  
  const markBtn = document.getElementById('btn-mark-completed');
  if (state.completedSentences.has(`${state.videoId}_${index}`)) {
    markBtn.innerHTML = '<i class="fa-solid fa-circle-check text-emerald-400 text-sm"></i><span class="text-emerald-400">تکمیل شده</span>';
  } else {
    markBtn.innerHTML = '<i class="fa-regular fa-circle-check text-sm"></i><span>تکمیل</span>';
  }
  
  const hasRecording = !!state.recordedAudios[index];
  const recGroup = document.getElementById('recording-playback-group');
  if (hasRecording) {
    recGroup.classList.remove('hidden');
    recGroup.classList.add('flex');
  } else {
    recGroup.classList.add('hidden');
    recGroup.classList.remove('flex');
    document.getElementById('accuracy-badge-box').classList.add('hidden');
    document.getElementById('stt-feedback-box').classList.add('hidden');
  }
  
  document.querySelectorAll('.transcript-card').forEach((card, idx) => {
    card.classList.toggle('active', idx === index);
  });
  
  if (state.autoScroll) {
    const activeCard = document.getElementById(`t-card-${index}`);
    if (activeCard) {
      activeCard.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }
  }
  
  if (seekVideo && state.player && state.player.seekTo) {
    try {
      state.player.seekTo(s.start, true);
      state.player.playVideo();
    } catch (e) {}
  }
}

function replayCurrentSentence() {
  if (!state.sentences.length) return;
  state.currentLoopCount = 0;
  setActiveSentenceIndex(state.currentIndex, true);
}

function prevSentence() {
  if (state.currentIndex > 0) {
    setActiveSentenceIndex(state.currentIndex - 1, true);
  }
}

function nextSentence() {
  if (state.currentIndex < state.sentences.length - 1) {
    setActiveSentenceIndex(state.currentIndex + 1, true);
  }
}

function toggleSentenceCompleted() {
  const key = `${state.videoId}_${state.currentIndex}`;
  if (state.completedSentences.has(key)) {
    state.completedSentences.delete(key);
  } else {
    state.completedSentences.add(key);
    state.stats.practiced = (state.stats.practiced || 0) + 1;
    saveStats();
    showToast('جمله به عنوان تمرین‌شده علامت‌گذاری شد! 👏', 'success');
  }
  localStorage.setItem('shadowtube_completed', JSON.stringify(Array.from(state.completedSentences)));
  setActiveSentenceIndex(state.currentIndex, false);
  renderTranscriptList();
  updateStatsUI();
}

// Render Transcript List
function renderTranscriptList() {
  const container = document.getElementById('transcript-list-container');
  container.innerHTML = '';
  
  if (!state.sentences.length) {
    container.innerHTML = '<div class="text-center py-12 text-slate-500 text-xs">هیچ جمله‌ای یافت نشد.</div>';
    document.getElementById('filtered-count-badge').textContent = '0 جمله';
    return;
  }
  
  document.getElementById('filtered-count-badge').textContent = `${state.sentences.length} جمله`;
  
  state.sentences.forEach((s, idx) => {
    const card = document.createElement('div');
    const isCompleted = state.completedSentences.has(`${state.videoId}_${idx}`);
    card.id = `t-card-${idx}`;
    card.className = `transcript-card bg-dark-900/90 rounded-xl p-3 border border-slate-800 cursor-pointer ${idx === state.currentIndex ? 'active' : ''} ${isCompleted ? 'completed' : ''}`;
    
    card.innerHTML = `
      <div class="flex items-start justify-between gap-2 mb-1">
        <div class="flex items-center gap-1.5">
          <span class="text-[10px] font-en font-bold text-teal-400/90 bg-teal-500/10 px-1.5 py-0.2 rounded">
            #${idx + 1}
          </span>
          <span class="text-[10px] font-en text-slate-400">
            ${formatTime(s.start)}
          </span>
        </div>
        <div class="flex items-center gap-1">
          <button class="t-play-btn w-5 h-5 rounded bg-dark-800 hover:bg-teal-500 hover:text-slate-950 text-slate-300 text-[9px] flex items-center justify-center transition-all" title="پخش این جمله">
            <i class="fa-solid fa-play"></i>
          </button>
        </div>
      </div>
      <p class="font-en text-xs sm:text-sm font-semibold text-slate-200 leading-snug mb-1 transcript-en-text" dir="ltr">
        ${s.text}
      </p>
      <p class="text-xs text-slate-400 line-clamp-2">
        ${s.persian || ''}
      </p>
    `;
    
    card.addEventListener('click', () => {
      setActiveSentenceIndex(idx, true);
    });
    
    container.appendChild(card);
  });
}

function filterTranscript(query) {
  const cards = document.querySelectorAll('.transcript-card');
  let matchCount = 0;
  
  cards.forEach((card, idx) => {
    const s = state.sentences[idx];
    if (!s) return;
    const match = s.text.toLowerCase().includes(query) || (s.persian && s.persian.toLowerCase().includes(query));
    if (match) {
      card.style.display = 'block';
      matchCount++;
    } else {
      card.style.display = 'none';
    }
  });
  
  document.getElementById('filtered-count-badge').textContent = `${matchCount} جمله`;
}

// Voice Recording
async function toggleVoiceRecording() {
  if (state.isRecording) {
    stopRecording();
  } else {
    startRecording();
  }
}

async function startRecording() {
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    state.audioStream = stream;
    state.audioChunks = [];
    
    state.mediaRecorder = new MediaRecorder(stream);
    state.mediaRecorder.ondataavailable = (e) => {
      if (e.data.size > 0) state.audioChunks.push(e.data);
    };
    
    state.mediaRecorder.onstop = () => {
      const audioBlob = new Blob(state.audioChunks, { type: 'audio/webm' });
      const audioUrl = URL.createObjectURL(audioBlob);
      state.recordedAudios[state.currentIndex] = { blob: audioBlob, url: audioUrl };
      
      const recGroup = document.getElementById('recording-playback-group');
      recGroup.classList.remove('hidden');
      recGroup.classList.add('flex');
      
      showToast('صدای شما با موفقیت ذخیره شد! 🎉', 'success');
      
      if (state.recognition && state.isRecognizing) {
        try { state.recognition.stop(); } catch (e) {}
      }
    };
    
    state.mediaRecorder.start();
    state.isRecording = true;
    
    document.getElementById('btn-record-voice').classList.remove('bg-red-500/90');
    document.getElementById('btn-record-voice').classList.add('bg-red-600', 'animate-pulse');
    document.getElementById('record-btn-text').textContent = 'توقف ضبط (M)';
    document.getElementById('waveform-placeholder').classList.add('hidden');
    
    startWaveformVisualizer(stream);
    
    if (state.recognition) {
      try {
        state.recognition.start();
        state.isRecognizing = true;
      } catch (e) {}
    }
    
  } catch (err) {
    showToast('دسترسی به میکروفون داده نشد. لطفا دسترسی دهید.', 'error');
  }
}

function stopRecording() {
  if (state.mediaRecorder && state.isRecording) {
    state.mediaRecorder.stop();
    state.isRecording = false;
    
    if (state.audioStream) {
      state.audioStream.getTracks().forEach(t => t.stop());
    }
    
    document.getElementById('btn-record-voice').classList.add('bg-red-500/90');
    document.getElementById('btn-record-voice').classList.remove('bg-red-600', 'animate-pulse');
    document.getElementById('record-btn-text').textContent = 'شروع ضبط صدا (M)';
  }
}

function startWaveformVisualizer(stream) {
  const canvas = document.getElementById('waveform-canvas');
  const ctx = canvas.getContext('2d');
  
  if (!state.audioContext) {
    state.audioContext = new (window.AudioContext || window.webkitAudioContext)();
  }
  
  const source = state.audioContext.createMediaStreamSource(stream);
  state.analyser = state.audioContext.createAnalyser();
  state.analyser.fftSize = 64;
  source.connect(state.analyser);
  
  const bufferLength = state.analyser.frequencyBinCount;
  const dataArray = new Uint8Array(bufferLength);
  
  function draw() {
    if (!state.isRecording) {
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      return;
    }
    requestAnimationFrame(draw);
    state.analyser.getByteFrequencyData(dataArray);
    
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    const barWidth = (canvas.width / bufferLength) * 1.5;
    let x = 0;
    
    for (let i = 0; i < bufferLength; i++) {
      const barHeight = (dataArray[i] / 255) * canvas.height;
      const grad = ctx.createLinearGradient(0, canvas.height, 0, 0);
      grad.addColorStop(0, '#14b8a6');
      grad.addColorStop(1, '#6366f1');
      ctx.fillStyle = grad;
      ctx.fillRect(x, canvas.height - barHeight, barWidth, barHeight);
      x += barWidth + 1;
    }
  }
  draw();
}

function playUserRecording() {
  const rec = state.recordedAudios[state.currentIndex];
  if (!rec) return;
  new Audio(rec.url).play();
  showToast('پخش صدای ضبط شده شما...', 'info');
}

function playSideBySide() {
  const rec = state.recordedAudios[state.currentIndex];
  if (!rec) return;
  const curr = state.sentences[state.currentIndex];
  if (!curr) return;
  
  if (state.player && state.player.seekTo) {
    try {
      state.player.seekTo(curr.start, true);
      state.player.playVideo();
    } catch (e) {}
  }
  new Audio(rec.url).play();
  showToast('پخش همزمان صدای شما و گوینده انگلیسی!', 'info');
}

function downloadRecording() {
  const rec = state.recordedAudios[state.currentIndex];
  if (!rec) return;
  const a = document.createElement('a');
  a.href = rec.url;
  a.download = `shadowing_sentence_${state.currentIndex + 1}.webm`;
  a.click();
}

// Pronunciation Analysis
function initSpeechRecognition() {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) return;
  
  state.recognition = new SpeechRecognition();
  state.recognition.continuous = false;
  state.recognition.interimResults = false;
  state.recognition.lang = 'en-US';
  
  state.recognition.onresult = (event) => {
    const transcript = event.results[0][0].transcript;
    evaluatePronunciation(transcript);
  };
  
  state.recognition.onerror = () => { state.isRecognizing = false; };
  state.recognition.onend = () => { state.isRecognizing = false; };
}

function evaluatePronunciation(userSpokenText) {
  const curr = state.sentences[state.currentIndex];
  if (!curr) return;
  
  const targetWords = curr.text.toLowerCase().replace(/[^a-zA-Z\\s]/g, '').split(/\\s+/);
  const spokenWords = userSpokenText.toLowerCase().replace(/[^a-zA-Z\\s]/g, '').split(/\\s+/);
  
  let matches = 0;
  const feedbackHtml = [];
  
  spokenWords.forEach(w => {
    if (targetWords.includes(w)) {
      matches++;
      feedbackHtml.push(`<span class="stt-word-correct">${w}</span>`);
    } else {
      feedbackHtml.push(`<span class="stt-word-extra">${w}</span>`);
    }
  });
  
  targetWords.forEach(tw => {
    if (!spokenWords.includes(tw)) {
      feedbackHtml.push(`<span class="stt-word-missed" title="کلمه جا افتاده">${tw}</span>`);
    }
  });
  
  const accuracy = Math.min(100, Math.round((matches / Math.max(1, targetWords.length)) * 100));
  
  document.getElementById('accuracy-badge-box').classList.remove('hidden');
  document.getElementById('accuracy-badge-box').classList.add('flex');
  document.getElementById('accuracy-score-text').textContent = `${accuracy}%`;
  
  const feedbackBox = document.getElementById('stt-feedback-box');
  feedbackBox.classList.remove('hidden');
  document.getElementById('stt-recognized-words').innerHTML = feedbackHtml.join(' ');
  
  state.stats.attempts = (state.stats.attempts || 0) + 1;
  state.stats.totalScore = (state.stats.totalScore || 0) + accuracy;
  saveStats();
  updateStatsUI();
  
  if (accuracy >= 80) {
    showToast(`تلفظ عالی! نمره: ${accuracy}% 🌟`, 'success');
  } else {
    showToast(`نمره تلفظ: ${accuracy}%. یک‌بار دیگر تکرار کنید! 💪`, 'info');
  }
}

// Dictionary Lookup
async function openDictionaryModal(word) {
  const clean = word.toLowerCase().replace(/[^a-zA-Z]/g, '');
  if (!clean) return;
  
  document.getElementById('dict-word-text').textContent = clean;
  document.getElementById('dict-phonetic-text').textContent = 'در حال جستجو...';
  document.getElementById('dict-part-of-speech').textContent = '...';
  document.getElementById('dict-persian-meaning').textContent = 'در حال دریافت...';
  document.getElementById('dict-definitions-list').innerHTML = '<div class="text-slate-500 text-xs">در حال بارگذاری...</div>';
  
  const modal = document.getElementById('dict-modal');
  modal.classList.remove('hidden');
  
  // Try free dictionary api
  try {
    const res = await fetch(`https://api.dictionaryapi.dev/api/v2/entries/en/${clean}`);
    if (res.ok) {
      const data = await res.json();
      const first = data[0];
      document.getElementById('dict-phonetic-text').textContent = first.phonetic || '';
      const firstMeaning = first.meanings && first.meanings[0];
      document.getElementById('dict-part-of-speech').textContent = firstMeaning ? firstMeaning.partOfSpeech : 'word';
      
      const defList = document.getElementById('dict-definitions-list');
      defList.innerHTML = '';
      if (first.meanings) {
        first.meanings.slice(0, 2).forEach(m => {
          m.definitions.slice(0, 2).forEach(d => {
            const div = document.createElement('div');
            div.className = 'bg-dark-900 p-2.5 rounded-lg border border-slate-800';
            div.innerHTML = `<div class="text-slate-200 font-medium">${d.definition}</div>`;
            defList.appendChild(div);
          });
        });
      }
      
      // Audio button
      document.getElementById('btn-dict-speak-audio').onclick = () => speakText(clean);
    }
  } catch (e) {}

  // Audio pronunciation button fallback
  document.getElementById('btn-dict-speak-audio').onclick = () => speakText(clean);

  // Persian translation
  try {
    const res = await fetch(`/api/dictionary?word=${clean}`);
    if (res.ok) {
      const data = await res.json();
      if (data.persian) document.getElementById('dict-persian-meaning').textContent = data.persian;
    }
  } catch (e) {}

  // Add to Wordbook
  const saveBtn = document.getElementById('btn-dict-add-wordbook');
  const isSaved = state.wordbook.some(w => w.word.toLowerCase() === clean);
  document.getElementById('dict-save-btn-text').textContent = isSaved ? 'در لغت‌نامه شما موجود است (حذف)' : 'افزودن به لغت‌نامه من (فلش‌کارت)';
  
  saveBtn.onclick = () => {
    toggleWordbookItem({
      word: clean,
      phonetic: document.getElementById('dict-phonetic-text').textContent,
      persian: document.getElementById('dict-persian-meaning').textContent,
      definition: '',
      example: '',
      contextSentence: state.sentences[state.currentIndex]?.text || '',
    });
    const updatedSaved = state.wordbook.some(w => w.word.toLowerCase() === clean);
    document.getElementById('dict-save-btn-text').textContent = updatedSaved ? 'در لغت‌نامه شما موجود است (حذف)' : 'افزودن به لغت‌نامه من (فلش‌کارت)';
  };
}

function speakText(text) {
  if ('speechSynthesis' in window) {
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = 'en-US';
    utterance.rate = 0.9;
    window.speechSynthesis.speak(utterance);
  }
}

// Wordbook & Flashcards
function toggleWordbookItem(item) {
  const idx = state.wordbook.findIndex(w => w.word.toLowerCase() === item.word.toLowerCase());
  if (idx !== -1) {
    state.wordbook.splice(idx, 1);
    showToast(`کلمه "${item.word}" حذف شد.`, 'info');
  } else {
    state.wordbook.unshift(item);
    showToast(`کلمه "${item.word}" ذخیره شد! ⭐`, 'success');
  }
  localStorage.setItem('shadowtube_wordbook', JSON.stringify(state.wordbook));
  updateWordbookBadge();
}

function updateWordbookBadge() {
  const badge = document.getElementById('wordbook-badge');
  const count = state.wordbook.length;
  if (count > 0) {
    badge.textContent = count;
    badge.classList.remove('hidden');
  } else {
    badge.classList.add('hidden');
  }
  document.getElementById('wb-count-badge').textContent = count;
}

function renderWordbookList() {
  const listContainer = document.getElementById('wordbook-list-view');
  listContainer.innerHTML = '';
  updateWordbookBadge();
  
  if (!state.wordbook.length) {
    listContainer.innerHTML = `
      <div class="text-center py-12 text-slate-500 text-xs">
        <i class="fa-solid fa-bookmark text-2xl text-slate-600 mb-2 block"></i>
        هنوز کلمه‌ای ذخیره نکرده‌اید.<br>
        روی هر کلمه‌ای در زیرنویس کلیک کنید تا آن را ذخیره کنید!
      </div>
    `;
    return;
  }
  
  state.wordbook.forEach((item) => {
    const div = document.createElement('div');
    div.className = 'bg-dark-900 border border-slate-800 rounded-xl p-3 flex items-start justify-between gap-3';
    div.innerHTML = `
      <div class="space-y-1 min-w-0">
        <div class="flex items-center gap-2">
          <h4 class="font-en font-bold text-base text-white">${item.word}</h4>
          ${item.phonetic ? `<span class="text-xs font-en text-slate-400">${item.phonetic}</span>` : ''}
          <button class="wb-audio-btn text-teal-400 hover:text-teal-300 text-xs p-1" title="تلفظ"><i class="fa-solid fa-volume-high"></i></button>
        </div>
        <p class="text-sm font-bold text-teal-300">${item.persian || ''}</p>
        ${item.contextSentence ? `<p class="text-[11px] text-slate-500 italic mt-1 font-en" dir="ltr">"${item.contextSentence}"</p>` : ''}
      </div>
      <button class="wb-del-btn text-slate-500 hover:text-red-400 p-1 transition-all" title="حذف">
        <i class="fa-solid fa-trash-can"></i>
      </button>
    `;
    
    div.querySelector('.wb-audio-btn').onclick = () => speakText(item.word);
    div.querySelector('.wb-del-btn').onclick = () => {
      toggleWordbookItem(item);
      renderWordbookList();
    };
    
    listContainer.appendChild(div);
  });
}

function initFlashcardQuiz() {
  if (!state.wordbook.length) {
    document.getElementById('flashcard-box').innerHTML = '<div class="text-slate-400 text-sm">هیچ لغتی برای تمرین موجود نیست.</div>';
    return;
  }
  state.flashcardIndex = 0;
  state.flashcardFlipped = false;
  renderFlashcard();
}

function renderFlashcard() {
  const item = state.wordbook[state.flashcardIndex];
  if (!item) return;
  
  state.flashcardFlipped = false;
  document.getElementById('fc-word').textContent = item.word;
  document.getElementById('fc-phonetic').textContent = item.phonetic || '';
  document.getElementById('fc-persian').textContent = item.persian || '';
  document.getElementById('fc-def').textContent = item.definition || '';
  document.getElementById('fc-back-meaning').classList.add('hidden');
}

function flipFlashcard() {
  const back = document.getElementById('fc-back-meaning');
  state.flashcardFlipped = !state.flashcardFlipped;
  if (state.flashcardFlipped) {
    back.classList.remove('hidden');
  } else {
    back.classList.add('hidden');
  }
}

function nextFlashcard() {
  if (state.flashcardIndex < state.wordbook.length - 1) {
    state.flashcardIndex++;
  } else {
    state.flashcardIndex = 0;
  }
  renderFlashcard();
}

function prevFlashcard() {
  if (state.flashcardIndex > 0) {
    state.flashcardIndex--;
  } else {
    state.flashcardIndex = state.wordbook.length - 1;
  }
  renderFlashcard();
}

function exportWordbookCSV() {
  if (!state.wordbook.length) {
    showToast('لغت‌نامه‌ای برای خروجی وجود ندارد.', 'error');
    return;
  }
  let csv = 'Word,Phonetic,Persian Meaning,Context\\n';
  state.wordbook.forEach(w => {
    csv += `"${w.word}","${w.phonetic || ''}","${w.persian || ''}","${w.contextSentence || ''}"\\n`;
  });
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `shadowtube_vocabulary_${Date.now()}.csv`;
  a.click();
  showToast('فایل CSV دانلود شد!', 'success');
}

function clearWordbook() {
  if (confirm('آیا مایلید تمام لغات ذخیره شده را پاک کنید؟')) {
    state.wordbook = [];
    localStorage.removeItem('shadowtube_wordbook');
    renderWordbookList();
    showToast('لغت‌نامه پاکسازی شد.', 'info');
  }
}

// Curated Videos
async function loadCuratedVideos() {
  const grid = document.getElementById('curated-grid');
  grid.innerHTML = '';
  
  const videoKeys = Object.keys(EMBEDDED_VIDEOS);
  videoKeys.forEach(vid => {
    const v = EMBEDDED_VIDEOS[vid];
    const card = document.createElement('div');
    card.className = 'curated-card bg-dark-900 border border-slate-800 rounded-xl p-3 flex flex-col justify-between gap-2.5 cursor-pointer';
    card.innerHTML = `
      <div class="flex items-start gap-3">
        <div class="relative w-24 h-16 rounded-lg overflow-hidden bg-black flex-shrink-0">
          <img src="https://i.ytimg.com/vi/${vid}/hqdefault.jpg" class="w-full h-full object-cover" alt="${v.title || vid}">
          <span class="absolute bottom-1 right-1 bg-black/80 font-en text-[10px] text-white px-1 rounded">${v.sentences ? v.sentences.length + ' جمله' : 'ویدیو'}</span>
        </div>
        <div class="min-w-0">
          <h4 class="font-bold text-xs sm:text-sm text-slate-100 line-clamp-1">${v.title || `ویدیو ${vid}`}</h4>
          <span class="text-[11px] text-teal-400 block mt-0.5">${v.totalSentences || v.sentences?.length || 0} جمله آماده</span>
        </div>
      </div>
    `;
    
    card.onclick = () => {
      document.getElementById('curated-modal').classList.add('hidden');
      document.getElementById('yt-url-input').value = `https://www.youtube.com/watch?v=${vid}`;
      loadNewVideo(vid);
    };
    
    grid.appendChild(card);
  });
}

// Custom SRT Apply
function applyCustomSRT() {
  const content = document.getElementById('custom-srt-textarea').value.trim();
  if (!content) {
    showToast('لطفا متن زیرنویس را وارد کنید.', 'error');
    return;
  }
  document.getElementById('custom-srt-modal').classList.add('hidden');
  
  // Client-side SRT parser
  const blocks = content.split(/\\n\\s*\\n/);
  const sentences = [];
  
  for (const block of blocks) {
    const lines = block.split('\\n').map(l => l.trim()).filter(Boolean);
    if (lines.length >= 2) {
      const timeMatch = lines[1].match(/(\\d{2}):(\\d{2}):(\\d{2})[,.](\\d{3})\\s*-->\\s*(\\d{2}):(\\d{2}):(\\d{2})[,.](\\d{3})/);
      if (timeMatch) {
        const h1 = parseInt(timeMatch[1]), m1 = parseInt(timeMatch[2]), s1 = parseInt(timeMatch[3]), ms1 = parseInt(timeMatch[4]);
        const h2 = parseInt(timeMatch[5]), m2 = parseInt(timeMatch[6]), s2 = parseInt(timeMatch[7]), ms2 = parseInt(timeMatch[8]);
        const start = +(h1 * 3600 + m1 * 60 + s1 + ms1 / 1000).toFixed(2);
        const end = +(h2 * 3600 + m2 * 60 + s2 + ms2 / 1000).toFixed(2);
        const text = lines.slice(2).join(' ').trim();
        if (text) {
          sentences.push({ id: sentences.length + 1, start, end, duration: +(end - start).toFixed(2), text, persian: '' });
        }
      }
    }
  }
  
  if (sentences.length === 0) {
    const lines = content.split('\\n').map(l => l.trim()).filter(Boolean);
    lines.forEach((line, idx) => {
      sentences.push({ id: idx + 1, start: idx * 4, end: (idx + 1) * 4, duration: 4, text: line, persian: '' });
    });
  }
  
  state.sentences = sentences;
  state.currentIndex = 0;
  renderTranscriptList();
  if (state.sentences.length > 0) {
    setActiveSentenceIndex(0, false);
  }
  showToast('زیرنویس سفارشی با موفقیت اعمال شد!', 'success');
}

// Keyboard Shortcuts
function handleKeyboardShortcuts(e) {
  if (['INPUT', 'TEXTAREA'].includes(e.target.tagName)) return;
  if (e.code === 'Space' || e.code === 'KeyR') {
    e.preventDefault();
    replayCurrentSentence();
  } else if (e.code === 'KeyD' || e.code === 'ArrowRight') {
    nextSentence();
  } else if (e.code === 'KeyA' || e.code === 'ArrowLeft') {
    prevSentence();
  } else if (e.code === 'KeyM') {
    toggleVoiceRecording();
  } else if (e.code === 'KeyH') {
    setSubtitleMode(state.subtitleMode === 'blur' ? 'dual' : 'blur');
  }
}

function setupModal(openBtnId, modalId, closeBtnId, onOpenCallback) {
  const modal = document.getElementById(modalId);
  if (!modal) return;
  if (openBtnId) {
    const openBtn = document.getElementById(openBtnId);
    if (openBtn) {
      openBtn.addEventListener('click', () => {
        modal.classList.remove('hidden');
        if (onOpenCallback) onOpenCallback();
      });
    }
  }
  if (closeBtnId) {
    const closeBtn = document.getElementById(closeBtnId);
    if (closeBtn) closeBtn.addEventListener('click', () => modal.classList.add('hidden'));
  }
  modal.addEventListener('click', (e) => {
    if (e.target === modal) modal.classList.add('hidden');
  });
}

function showToast(msg, type = 'info') {
  const toast = document.getElementById('toast');
  const txt = document.getElementById('toast-text');
  const icon = document.getElementById('toast-icon');
  if (!toast || !txt || !icon) return;
  
  txt.textContent = msg;
  if (type === 'success') {
    icon.className = 'fa-solid fa-circle-check text-emerald-400 text-sm';
  } else if (type === 'error') {
    icon.className = 'fa-solid fa-circle-exclamation text-red-400 text-sm';
  } else {
    icon.className = 'fa-solid fa-circle-info text-teal-400 text-sm';
  }
  
  toast.classList.remove('opacity-0', 'translate-y-4');
  toast.classList.add('opacity-100', 'translate-y-0');
  
  setTimeout(() => {
    toast.classList.remove('opacity-100', 'translate-y-0');
    toast.classList.add('opacity-0', 'translate-y-4');
  }, 3500);
}

function updateStatsUI() {
  const pracEl = document.getElementById('stat-practiced');
  const accEl = document.getElementById('stat-accuracy');
  if (pracEl) pracEl.textContent = state.stats.practiced || 0;
  const avg = state.stats.attempts ? Math.round(state.stats.totalScore / state.stats.attempts) : 0;
  if (accEl) accEl.textContent = `${avg}%`;
}

function saveStats() {
  localStorage.setItem('shadowtube_stats', JSON.stringify(state.stats));
}

function formatTime(seconds) {
  const m = Math.floor(seconds / 60);
  const s = Math.floor(seconds % 60);
  return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
}
"""

app_js_final = app_js_template.replace("__EMBEDDED_DB__", json.dumps(embedded_db, ensure_ascii=False))

with open("app/static/app.js", "w", encoding="utf-8") as fp:
    fp.write(app_js_final)

print("Generated app/static/app.js successfully!")
