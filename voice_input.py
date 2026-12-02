"""
GrievanceIQ - Browser Voice-to-Text Component (Web Speech API)
Uses SpeechRecognition / webkitSpeechRecognition via st.components.v2.
Supports English (India: en-IN) and all 22 scheduled Indian languages where supported by the browser.
Never stores or transmits audio recordings and never auto-submits grievances.
"""
import streamlit.components.v2 as cv2

_VOICE_HTML = """
<div class="vq-wrap" role="region" aria-label="Voice to Text Grievance Input">
  <div class="vq-top">
    <span class="vq-title" id="vqTitle">🎙 Voice Input</span>
    <span class="vq-status vq-ready" id="vqStatus" role="status" aria-live="polite">Ready to listen</span>
  </div>

  <div class="vq-lang-row">
    <label for="vqLang" class="vq-lbl" id="vqLangLbl">Speech Language</label>
    <select id="vqLang" class="vq-select" aria-label="Speech recognition language">
      <option value="en-IN">English (India) — en-IN</option>
      <option value="hi-IN">हिन्दी (Hindi) — hi-IN</option>
      <option value="as-IN">অসমীয়া (Assamese) — as-IN</option>
      <option value="bn-IN">বাংলা (Bengali) — bn-IN</option>
      <option value="brx-IN">बड़ो (Bodo) — brx-IN</option>
      <option value="doi-IN">डोगरी (Dogri) — doi-IN</option>
      <option value="gu-IN">ગુજરાતી (Gujarati) — gu-IN</option>
      <option value="kn-IN">ಕನ್ನಡ (Kannada) — kn-IN</option>
      <option value="ks-IN">कॉशुर (Kashmiri) — ks-IN</option>
      <option value="kok-IN">कोंकणी (Konkani) — kok-IN</option>
      <option value="mai-IN">मैथिली (Maithili) — mai-IN</option>
      <option value="ml-IN">മലയാളം (Malayalam) — ml-IN</option>
      <option value="mni-IN">মৈতৈলোন্ (Manipuri) — mni-IN</option>
      <option value="mr-IN">मराठी (Marathi) — mr-IN</option>
      <option value="ne-IN">नेपाली (Nepali) — ne-IN</option>
      <option value="or-IN">ଓଡ଼ିଆ (Odia) — or-IN</option>
      <option value="pa-Guru-IN">ਪੰਜਾਬੀ (Punjabi) — pa-Guru-IN</option>
      <option value="sa-IN">संस्कृतम् (Sanskrit) — sa-IN</option>
      <option value="sat-IN">ᱥᱟᱱᱛᱟᱲᱤ (Santali) — sat-IN</option>
      <option value="sd-IN">سنڌي (Sindhi) — sd-IN</option>
      <option value="ta-IN">தமிழ் (Tamil) — ta-IN</option>
      <option value="te-IN">తెలుగు (Telugu) — te-IN</option>
      <option value="ur-IN">اردو (Urdu) — ur-IN</option>
    </select>
  </div>

  <div class="vq-btn-row">
    <button type="button" id="vqStart" class="vq-btn vq-btn-start" aria-label="Start voice recording">
      <span class="vq-mic-dot" id="vqDot" aria-hidden="true"></span>
      <span id="vqStartTxt">🎙 Start Recording</span>
    </button>
    <button type="button" id="vqStop" class="vq-btn vq-btn-stop" disabled aria-label="Stop voice recording">
      ⏹ <span id="vqStopTxt">Stop</span>
    </button>
    <button type="button" id="vqClear" class="vq-btn vq-btn-clear" aria-label="Clear transcription preview">
      ✕ <span id="vqClearTxt">Clear</span>
    </button>
  </div>

  <div class="vq-preview-box" id="vqPreviewBox">
    <div class="vq-preview-hdr" id="vqPrevHdr">Recognized Text Preview</div>
    <div class="vq-preview-text" id="vqPreview">
      <span class="vq-placeholder" id="vqPh">Click Start Recording and speak your grievance clearly...</span>
    </div>
  </div>

  <div class="vq-note" id="vqCompatNote">
    Browser speech recognition varies by browser/OS (best in Chrome/Edge). Recognized text appears in the Description box for your review before submitting.
  </div>
</div>
"""

_VOICE_CSS = """
.vq-wrap {
  font-family: "Noto Sans Devanagari", "Nirmala UI", system-ui, -apple-system, sans-serif;
  background: rgba(255, 255, 255, 0.94);
  border: 1px solid #cbd5e1;
  border-top: 3px solid #0d9488;
  border-radius: 12px;
  padding: 0.85rem 0.95rem;
  color: #0f172a;
  box-sizing: border-box;
}
.vq-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  margin-bottom: 0.6rem;
}
.vq-title {
  font-weight: 700;
  font-size: 0.92rem;
  color: #0f2942;
}
.vq-status {
  font-size: 0.74rem;
  font-weight: 600;
  padding: 2px 9px;
  border-radius: 999px;
  border: 1px solid transparent;
}
.vq-ready      { background: #eff6ff; color: #1e40af; border-color: #bfdbfe; }
.vq-listening  { background: #fef2f2; color: #991b1b; border-color: #fecaca; }
.vq-processing { background: #fff7ed; color: #9a3412; border-color: #fed7aa; }
.vq-done       { background: #dcfce7; color: #166534; border-color: #86efac; }
.vq-error      { background: #fee2e2; color: #991b1b; border-color: #fca5a5; }
.vq-lang-row {
  margin-bottom: 0.6rem;
}
.vq-lbl {
  display: block;
  font-size: 0.76rem;
  font-weight: 600;
  color: #475569;
  margin-bottom: 3px;
}
.vq-select {
  width: 100%;
  padding: 6px 8px;
  border-radius: 8px;
  border: 1px solid #cbd5e1;
  background: #ffffff;
  color: #0f172a;
  font-size: 0.84rem;
}
.vq-btn-row {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
  margin-bottom: 0.65rem;
}
.vq-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 7px 10px;
  border-radius: 8px;
  font-size: 0.82rem;
  font-weight: 600;
  cursor: pointer;
  border: 1px solid transparent;
  min-height: 36px;
  transition: background-color 0.15s ease, border-color 0.15s ease;
}
.vq-btn:focus-visible, .vq-select:focus-visible {
  outline: 3px solid #0d9488;
  outline-offset: 2px;
}
.vq-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
.vq-btn-start {
  flex: 1.5;
  background: #0f2942;
  color: #ffffff;
  border-color: #0d9488;
}
.vq-btn-start:hover:not(:disabled) {
  background: #0d9488;
}
.vq-btn-start.recording {
  background: #b91c1c;
  border-color: #991b1b;
}
.vq-btn-stop {
  flex: 0.9;
  background: #ffffff;
  color: #0f172a;
  border-color: #cbd5e1;
}
.vq-btn-stop:hover:not(:disabled) {
  background: #f1f5f9;
}
.vq-btn-clear {
  flex: 0.8;
  background: #ffffff;
  color: #475569;
  border-color: #cbd5e1;
}
.vq-btn-clear:hover:not(:disabled) {
  background: #f8fafc;
  color: #0f172a;
}
.vq-mic-dot {
  display: none;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #fecaca;
}
.vq-btn-start.recording .vq-mic-dot {
  display: inline-block;
  animation: vqPulse 1.1s ease-in-out infinite;
}
@keyframes vqPulse {
  0%, 100% { transform: scale(1); opacity: 1; }
  50% { transform: scale(1.45); opacity: 0.55; }
}
@media (prefers-reduced-motion: reduce) {
  .vq-btn-start.recording .vq-mic-dot {
    animation: none !important;
  }
  .vq-btn { transition: none !important; }
}
.vq-preview-box {
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  padding: 0.55rem 0.7rem;
  margin-bottom: 0.5rem;
}
.vq-preview-hdr {
  font-size: 0.72rem;
  font-weight: 700;
  color: #475569;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  margin-bottom: 3px;
}
.vq-preview-text {
  font-size: 0.84rem;
  line-height: 1.5;
  min-height: 44px;
  max-height: 110px;
  overflow-y: auto;
  word-wrap: break-word;
}
.vq-placeholder { color: #64748b; font-style: italic; }
.vq-interim { color: #64748b; font-style: italic; }
.vq-final { color: #0f172a; font-weight: 500; }
.vq-note {
  font-size: 0.73rem;
  color: #475569;
  line-height: 1.45;
}
"""

_VOICE_JS = """
export default function(component) {
  const { setTriggerValue, parentElement, data } = component;
  const root = parentElement;

  const statusEl = root.getElementById("vqStatus");
  const langSel = root.getElementById("vqLang");
  const startBtn = root.getElementById("vqStart");
  const stopBtn = root.getElementById("vqStop");
  const clearBtn = root.getElementById("vqClear");
  const startTxt = root.getElementById("vqStartTxt");
  const stopTxt = root.getElementById("vqStopTxt");
  const clearTxt = root.getElementById("vqClearTxt");
  const previewEl = root.getElementById("vqPreview");
  const titleEl = root.getElementById("vqTitle");
  const langLbl = root.getElementById("vqLangLbl");
  const prevHdr = root.getElementById("vqPrevHdr");
  const compatNote = root.getElementById("vqCompatNote");

  const uiLang = (data && data.ui_lang) || "en";
  const defaultSpeechLang = (data && data.default_lang) || "en-IN";
  if (langSel && !langSel.dataset.initDone) {
    langSel.value = defaultSpeechLang;
    langSel.dataset.initDone = "1";
  }

  const LABELS = {
    en: {
      title: "🎙 Voice Input",
      langLbl: "Speech Language",
      start: "🎙 Start Recording",
      recording: "Listening...",
      stop: "Stop",
      clear: "Clear",
      prevHdr: "Recognized Text Preview",
      ph: "Click Start Recording and speak your grievance clearly...",
      note: "Browser speech recognition varies by browser/OS (best in Chrome/Edge). Recognized text appears in the Description box for your review before submitting.",
      ready: "Ready to listen",
      listening: "Listening...",
      processing: "Processing speech",
      completed: "Transcription completed",
      denied: "Microphone permission denied",
      langUnsupported: "Language not supported in this browser",
      unavailable: "Voice recognition unavailable",
      unavailNote: "Voice recognition unavailable in this browser. Please type your grievance manually in the description box.",
    },
    hi: {
      title: "🎙 आवाज़ से लिखें (वॉइस इनपुट)",
      langLbl: "बोलने की भाषा",
      start: "🎙 रिकॉर्डिंग शुरू करें",
      recording: "सुन रहा है...",
      stop: "रोकें",
      clear: "साफ़ करें",
      prevHdr: "पहचाना गया पाठ",
      ph: "रिकॉर्डिंग शुरू करें बटन दबाएँ और अपनी शिकायत स्पष्ट बोलें...",
      note: "ब्राउज़र वॉइस पहचान ब्राउज़र और डिवाइस पर निर्भर करती है (Chrome/Edge में बेहतर)। बोलने के बाद पाठ विवरण बॉक्स में दिखेगा जिसे आप संपादित कर सकते हैं।",
      ready: "सुनने के लिए तैयार",
      listening: "सुन रहा है...",
      processing: "आवाज़ संसाधित हो रही है",
      completed: "लेखन पूर्ण हुआ",
      denied: "माइक्रोफ़ोन अनुमति अस्वीकृत",
      langUnsupported: "यह भाषा इस ब्राउज़र में समर्थित नहीं है",
      unavailable: "वॉइस पहचान उपलब्ध नहीं",
      unavailNote: "इस ब्राउज़र में वॉइस पहचान उपलब्ध नहीं है। कृपया विवरण बॉक्स में टाइप करके शिकायत दर्ज करें।",
    }
  };
  const L = LABELS[uiLang] || LABELS.en;
  if (titleEl) titleEl.textContent = L.title;
  if (langLbl) langLbl.textContent = L.langLbl;
  if (startTxt) startTxt.textContent = L.start;
  if (stopTxt) stopTxt.textContent = L.stop;
  if (clearTxt) clearTxt.textContent = L.clear;
  if (prevHdr) prevHdr.textContent = L.prevHdr;
  if (compatNote) compatNote.textContent = L.note;

  function setStatus(text, cls) {
    if (!statusEl) return;
    statusEl.textContent = text;
    statusEl.className = "vq-status " + cls;
  }

  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRec) {
    setStatus(L.unavailable, "vq-error");
    if (startBtn) startBtn.disabled = true;
    if (stopBtn) stopBtn.disabled = true;
    if (previewEl) {
      previewEl.innerHTML = "";
      const sp = document.createElement("span");
      sp.className = "vq-placeholder";
      sp.textContent = L.unavailNote;
      previewEl.appendChild(sp);
    }
    return () => {};
  }

  let recognition = null;
  let isListening = false;
  let committedText = "";
  let interimText = "";
  let seq = (window.__vqSeq || 0);
  let lastSentKey = "";

  function renderPreview() {
    if (!previewEl) return;
    previewEl.innerHTML = "";
    if (!committedText && !interimText) {
      const ph = document.createElement("span");
      ph.className = "vq-placeholder";
      ph.textContent = L.ph;
      previewEl.appendChild(ph);
      return;
    }
    if (committedText) {
      const fSpan = document.createElement("span");
      fSpan.className = "vq-final";
      fSpan.textContent = committedText + " ";
      previewEl.appendChild(fSpan);
    }
    if (interimText) {
      const iSpan = document.createElement("span");
      iSpan.className = "vq-interim";
      iSpan.textContent = interimText;
      previewEl.appendChild(iSpan);
    }
  }

  function pushToStreamlit(textVal) {
    const clean = (textVal || "").trim();
    if (!clean || clean === lastSentKey) return;
    lastSentKey = clean;
    seq += 1;
    window.__vqSeq = seq;
    setTriggerValue("transcript", {
      text: clean,
      seq: seq,
      lang: langSel ? langSel.value : defaultSpeechLang
    });
  }

  function cleanupRecognition() {
    isListening = false;
    if (startBtn) {
      startBtn.disabled = false;
      startBtn.classList.remove("recording");
    }
    if (startTxt) startTxt.textContent = L.start;
    if (stopBtn) stopBtn.disabled = true;
    if (recognition) {
      try { recognition.onresult = null; recognition.onerror = null; recognition.onend = null; recognition.abort(); } catch (e) {}
      recognition = null;
    }
  }

  startBtn.onclick = () => {
    if (isListening) return;
    committedText = "";
    interimText = "";
    lastSentKey = "";
    renderPreview();

    try {
      recognition = new SpeechRec();
      recognition.lang = langSel ? langSel.value : defaultSpeechLang;
      recognition.continuous = true;
      recognition.interimResults = true;
      recognition.maxAlternatives = 1;

      recognition.onstart = () => {
        isListening = true;
        startBtn.disabled = true;
        startBtn.classList.add("recording");
        if (startTxt) startTxt.textContent = L.recording;
        stopBtn.disabled = false;
        setStatus(L.listening, "vq-listening");
      };

      recognition.onresult = (event) => {
        let newInterim = "";
        for (let i = event.resultIndex; i < event.results.length; i++) {
          const res = event.results[i];
          const chunk = (res[0] && res[0].transcript) ? res[0].transcript.trim() : "";
          if (!chunk) continue;
          if (res.isFinal) {
            committedText = committedText ? (committedText + " " + chunk) : chunk;
          } else {
            newInterim = newInterim ? (newInterim + " " + chunk) : chunk;
          }
        }
        interimText = newInterim;
        renderPreview();
      };

      recognition.onerror = (event) => {
        const err = event && event.error;
        if (err === "not-allowed" || err === "service-not-allowed") {
          setStatus(L.denied, "vq-error");
        } else if (err === "language-not-supported") {
          setStatus(L.langUnsupported, "vq-error");
        } else if (err === "no-speech") {
          setStatus(L.ready, "vq-ready");
        } else {
          setStatus(L.unavailable + (err ? " (" + err + ")" : ""), "vq-error");
        }
        cleanupRecognition();
      };

      recognition.onend = () => {
        const wasListening = isListening;
        isListening = false;
        if (startBtn) {
          startBtn.disabled = false;
          startBtn.classList.remove("recording");
        }
        if (startTxt) startTxt.textContent = L.start;
        if (stopBtn) stopBtn.disabled = true;

        const finalOut = (committedText || interimText).trim();
        interimText = "";
        renderPreview();
        if (finalOut) {
          setStatus(L.completed, "vq-done");
          pushToStreamlit(finalOut);
        } else if (wasListening && statusEl && !statusEl.classList.contains("vq-error")) {
          setStatus(L.ready, "vq-ready");
        }
        recognition = null;
      };

      setStatus(L.processing, "vq-processing");
      recognition.start();
    } catch (e) {
      setStatus(L.unavailable, "vq-error");
      cleanupRecognition();
    }
  };

  stopBtn.onclick = () => {
    if (!recognition || !isListening) return;
    setStatus(L.processing, "vq-processing");
    try { recognition.stop(); } catch (e) { cleanupRecognition(); }
  };

  clearBtn.onclick = () => {
    committedText = "";
    interimText = "";
    lastSentKey = "";
    renderPreview();
    if (!isListening) {
      setStatus(L.ready, "vq-ready");
    }
  };

  setStatus(L.ready, "vq-ready");
  renderPreview();

  return () => {
    cleanupRecognition();
  };
}
"""

_VOICE_COMPONENT = cv2.component(
    "grievance_voice_input",
    html=_VOICE_HTML,
    css=_VOICE_CSS,
    js=_VOICE_JS,
)


def render_voice_input(ui_lang: str = "en"):
    """Mounts the Web Speech API voice input widget and returns trigger payload."""
    default_speech = "hi-IN" if ui_lang == "hi" else "en-IN"
    return _VOICE_COMPONENT(
        key="voice_grievance_widget",
        data={"ui_lang": ui_lang, "default_lang": default_speech},
        on_transcript_change=lambda: None,
    )
