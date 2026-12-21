import base64
import io
import json
import numpy as np
import streamlit as st
import streamlit.components.v1 as components
from gtts import gTTS

st.set_page_config(page_title="Sign Language Translator", layout="centered")
st.title("Sign Language Translator")
st.write("Click **Start Camera**, show a trained sign, and hold it steady.")

MODEL_FILE = "sign_project/model.npz"

PHRASES = {
    # Greetings & Basics
    "HELLO": "Hello",
    "BYE": "Goodbye",
    "YES": "Yes",
    "NO": "No",
    "PLEASE": "Please",
    "THANKS": "Thank you",
    "SORRY": "I am sorry",
    # Urgent & Daily Needs
    "HELP": "I need help",
    "WATER": "I need water",
    "FOOD": "I am hungry",
    "PAIN": "I am in pain",
    "DOCTOR": "Call a doctor",
    "RESTROOM": "Where is the restroom?",
    # Responses & Feelings
    "OK": "I am okay",
    "GOOD": "Good",
    "BAD": "Bad",
    "WAIT": "Please wait",
    "STOP": "Stop",
}

@st.cache_data
def load_model_json():
    data = np.load(MODEL_FILE)
    X = np.round(data["X"], 5).tolist()
    y = [str(label) for label in data["y"].tolist()]
    return json.dumps({"X": X, "y": y})

@st.cache_data
def make_audio_clips():
    clips = {}
    for phrase in PHRASES.values():
        mp3_fp = io.BytesIO()
        gTTS(text=phrase, lang="en").write_to_fp(mp3_fp)
        clips[phrase] = "data:audio/mp3;base64," + base64.b64encode(mp3_fp.getvalue()).decode()
    return json.dumps(clips)

model_json = load_model_json()
audio_json = make_audio_clips()

html_code = f"""
<!DOCTYPE html>
<html>
<head>
  <style>
    body {{ font-family: sans-serif; color: white; background: transparent; text-align: center; margin: 0; }}
    .video-box {{ position: relative; display: inline-block; width: 100%; max-width: 640px; border-radius: 12px; overflow: hidden; background: #111; border: 1px solid #333; }}
    video {{ display: none; }}
    canvas {{ width: 100%; height: auto; display: block; }}
    .controls {{ margin-top: 12px; display: flex; gap: 10px; justify-content: center; flex-wrap: wrap; }}
    button {{
      padding: 10px 18px; font-size: 15px; font-weight: bold; border: none; border-radius: 8px; cursor: pointer;
    }}
    .start-btn {{ background: #ff4b4b; color: white; }}
    .stop-btn {{ background: #d32f2f; color: white; }}
    .speak-btn {{ background: #00c853; color: white; }}
    .undo-btn {{ background: #444; color: white; }}
    .clear-btn {{ background: #222; color: white; border: 1px solid #555; }}
    #status {{ margin-top: 8px; font-size: 14px; color: #ccc; }}
  </style>
</head>
<body>
  <div class="video-box">
    <video id="input_video" playsinline autoplay muted></video>
    <canvas id="output_canvas" width="640" height="480"></canvas>
  </div>
  <div id="status">Loading AI hand tracker...</div>
  <div class="controls">
    <button id="camToggleBtn" class="start-btn" onclick="toggleCam()">Start Camera</button>
    <button class="speak-btn" onclick="speakSentence()">Speak Sentence</button>
    <button class="undo-btn" onclick="undoLast()">Undo Last</button>
    <button class="clear-btn" onclick="clearAll()">Clear All</button>
  </div>
  <audio id="player"></audio>

<script>
const CDN_BASE = "https://cdn." + "jsdelivr.net/npm/@mediapipe";

function loadScript(src) {{
  return new Promise((resolve, reject) => {{
    const s = document.createElement("script");
    s.src = src;
    s.crossOrigin = "anonymous";
    s.onload = resolve;
    s.onerror = () => reject(new Error("Failed to load " + src));
    document.head.appendChild(s);
  }});
}}

const MODEL = {model_json};
const AUDIO_CLIPS = {audio_json};
const K = Math.min(7, MODEL.X.length - 1);
const CONF_MIN = 0.70;
const WINDOW = 12, MIN_VOTES = 0.75, HOLD_MS = 800;

const PHRASES = {json.dumps(PHRASES)};

let sentence = [];
let hist = [];
let candidate = null, since = 0, lastAccepted = null;
let running = false;
let hands = null;
const player = document.getElementById("player");

function playQueue(phrases) {{
  if (!phrases || phrases.length === 0) return;
  let i = 0;
  function playNext() {{
    if (i >= phrases.length) return;
    const src = AUDIO_CLIPS[phrases[i]];
    i++;
    if (!src) {{ playNext(); return; }}
    player.src = src;
    player.onended = playNext;
    player.play().catch(err => {{
      document.getElementById("status").innerText = "Audio notice: " + err.message;
    }});
  }}
  playNext();
}}

function extractFeatures(landmarks) {{
  const wx = landmarks[0].x, wy = landmarks[0].y, wz = landmarks[0].z;
  const pts = landmarks.map(p => [p.x - wx, p.y - wy, p.z - wz]);
  const scale = Math.hypot(pts[9][0], pts[9][1], pts[9][2]);
  const flat = [];
  for (let i = 0; i < 21; i++) {{
    flat.push(scale > 1e-6 ? pts[i][0] / scale : pts[i][0]);
    flat.push(scale > 1e-6 ? pts[i][1] / scale : pts[i][1]);
    flat.push(scale > 1e-6 ? pts[i][2] / scale : pts[i][2]);
  }}
  return flat;
}}

function predictSign(feat) {{
  const dists = MODEL.X.map((row, idx) => {{
    let sum = 0;
    for (let j = 0; j < 63; j++) {{
      const diff = row[j] - feat[j];
      sum += diff * diff;
    }}
    return {{ d: sum, label: MODEL.y[idx] }};
  }});
  dists.sort((a, b) => a.d - b.d);
  const counts = {{}};
  let bestLabel = null, bestCount = 0;
  for (let i = 0; i < K; i++) {{
    const lbl = dists[i].label;
    counts[lbl] = (counts[lbl] || 0) + 1;
    if (counts[lbl] > bestCount) {{
      bestCount = counts[lbl];
      bestLabel = lbl;
    }}
  }}
  return {{ label: bestLabel, conf: bestCount / K }};
}}

function smoothLabel(label) {{
  hist.push(label);
  if (hist.length > WINDOW) hist.shift();
  const counts = {{}};
  let top = null, topCount = 0;
  for (const item of hist) {{
    const key = item === null ? "__NONE__" : item;
    counts[key] = (counts[key] || 0) + 1;
    if (counts[key] > topCount) {{
      topCount = counts[key];
      top = item;
    }}
  }}
  if (top === null) {{
    candidate = null;
    lastAccepted = null;
    return null;
  }}
  if (topCount < MIN_VOTES * WINDOW) {{
    candidate = null;
    return null;
  }}
  const now = performance.now();
  if (top !== candidate) {{
    candidate = top;
    since = now;
    return null;
  }}
  if (top !== lastAccepted && (now - since) >= HOLD_MS) {{
    lastAccepted = top;
    return top;
  }}
  return null;
}}

const videoEl = document.getElementById("input_video");
const canvasEl = document.getElementById("output_canvas");
const ctx = canvasEl.getContext("2d");
const toggleBtn = document.getElementById("camToggleBtn");

async function setupMediaPipe() {{
  try {{
    await loadScript(CDN_BASE + "/drawing_utils/drawing_utils.js");
    await loadScript(CDN_BASE + "/hands/hands.js");
    hands = new Hands({{
      locateFile: (file) => CDN_BASE + "/hands/" + file
    }});
    hands.setOptions({{
      maxNumHands: 1,
      modelComplexity: 1,
      minDetectionConfidence: 0.6,
      minTrackingConfidence: 0.6
    }});
    hands.onResults((results) => {{
      if (!running) return;
      ctx.save();
      ctx.clearRect(0, 0, canvasEl.width, canvasEl.height);
      ctx.translate(canvasEl.width, 0);
      ctx.scale(-1, 1);
      ctx.drawImage(results.image, 0, 0, canvasEl.width, canvasEl.height);

      let detected = null;
      if (results.multiHandLandmarks && results.multiHandLandmarks.length > 0) {{
        const hand = results.multiHandLandmarks[0];
        drawConnectors(ctx, hand, HAND_CONNECTIONS, {{ color: "#00FF00", lineWidth: 3 }});
        drawLandmarks(ctx, hand, {{ color: "#FF0000", lineWidth: 1, radius: 4 }});
        const res = predictSign(extractFeatures(hand));
        if (res.conf >= CONF_MIN) detected = res.label;
      }}
      ctx.restore();

      const accepted = smoothLabel(detected);
      if (accepted) {{
        const phrase = PHRASES[accepted] || accepted;
        sentence.push(phrase);
        playQueue([phrase]);
      }}

      ctx.fillStyle = "rgba(0, 0, 0, 0.75)";
      ctx.fillRect(0, canvasEl.height - 55, canvasEl.width, 55);
      ctx.fillStyle = "#FFFFFF";
      ctx.font = "bold 24px sans-serif";
      ctx.fillText(sentence.join(" ").slice(-42), 15, canvasEl.height - 18);

      ctx.fillStyle = "#00FF00";
      ctx.font = "bold 22px sans-serif";
      ctx.fillText("seeing: " + (detected || "None"), 15, 35);
    }});
    document.getElementById("status").innerText = "Ready! Click 'Start Camera' to begin";
  }} catch (e) {{
    document.getElementById("status").innerText = "Script load error: " + e.message;
  }}
}}

setupMediaPipe();

async function processLoop() {{
  if (!running) return;
  if (videoEl.readyState >= 2 && hands) {{
    await hands.send({{ image: videoEl }});
  }}
  requestAnimationFrame(processLoop);
}}

function toggleCam() {{
  if (running) {{
    stopCam();
  }} else {{
    startCam();
  }}
}}

async function startCam() {{
  if (running) return;
  if (!hands) {{
    document.getElementById("status").innerText = "Still loading AI tracker, wait 1 second and click again...";
    return;
  }}
  // Unlock HTML5 audio playback on direct user click
  player.play().catch(() => {{}});
  document.getElementById("status").innerText = "Requesting camera access...";
  try {{
    const stream = await navigator.mediaDevices.getUserMedia({{
      video: {{ width: 640, height: 480, facingMode: "user" }},
      audio: false
    }});
    videoEl.srcObject = stream;
    await videoEl.play();
    running = true;
    toggleBtn.innerText = "Stop Camera";
    toggleBtn.className = "stop-btn";
    document.getElementById("status").innerText = "Live camera active";
    processLoop();
  }} catch (err) {{
    document.getElementById("status").innerText = "Camera error: " + err.name + " - " + err.message;
  }}
}}

function stopCam() {{
  running = false;
  if (videoEl.srcObject) {{
    videoEl.srcObject.getTracks().forEach(track => track.stop());
    videoEl.srcObject = null;
  }}
  ctx.clearRect(0, 0, canvasEl.width, canvasEl.height);
  toggleBtn.innerText = "Start Camera";
  toggleBtn.className = "start-btn";
  document.getElementById("status").innerText = "Camera stopped";
}}

function speakSentence() {{
  if (sentence.length === 0) return;
  playQueue(sentence);
}}

function undoLast() {{
  sentence.pop();
}}

function clearAll() {{
  sentence = [];
}}
</script>
</body>
</html>
"""

components.html(html_code, height=620)
