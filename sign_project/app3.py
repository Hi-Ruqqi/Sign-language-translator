import base64
import io
import json
import numpy as np
import streamlit as st
import streamlit.components.v1 as components
from gtts import gTTS

# ---------------- PAGE CONFIG ----------------

st.set_page_config(
    page_title="Signify | Sign Language Translator",
    page_icon="🎀",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ---------------- CUSTOM CSS ----------------

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Playfair+Display:wght@500;600;700&display=swap');
:root {
  --camel:#C6B39A; --boho:#7B694E; --rubine:#8D3A3C;
  --tamarind:#3B1319; --roast:#280B0F; --paper:#E9DDCC;
  --cream:#F4EBDD; --ink:#321B18; --muted:#765F50;
}
* { font-family:'DM Sans',sans-serif; }
.stApp {
  color:var(--ink);
  background:#A89579;
}
html, body, [data-testid="stAppViewContainer"], section.main {
    scroll-behavior: smooth !important;
}
#live-camera {
    scroll-margin-top: 28px;
}
header { visibility:hidden; }
.block-container {
  max-width:1180px; padding:24px 30px 34px; margin:24px auto 38px;
  background:var(--paper); border:7px solid rgba(244,235,221,.9);
  border-radius:28px; box-shadow:0 20px 55px rgba(40,11,15,.22);
}
/* Burgundy navigation strip inspired by the reference */
.site-nav {
  display:flex; align-items:center; justify-content:space-between; gap:18px;
  background:var(--tamarind); color:var(--cream); border-radius:40px;
  padding:13px 22px; margin:2px 0 24px; box-shadow:0 7px 18px rgba(40,11,15,.15);
}
.site-brand { display:flex; align-items:center; gap:12px; font-family:'Playfair Display',serif; font-size:25px; font-weight:700; letter-spacing:1.5px; white-space:nowrap; color:#F4EBDD; text-shadow:0 2px 0 #7B2D35, 0 4px 14px rgba(0,0,0,.28); }
.site-brand span { font-family:'Playfair Display',serif; font-style:italic; font-weight:700; letter-spacing:1.7px; background:linear-gradient(110deg,#F4EBDD 0%,#C6B39A 48%,#fff4e7 75%,#B98B78 100%); -webkit-background-clip:text; background-clip:text; color:transparent; }
.nav-live { display:inline-flex; align-items:center; justify-content:center; flex:0 0 auto; padding:10px 17px; border-radius:24px; background:linear-gradient(135deg,#C6B39A,#E9DDCC); color:#3B1319 !important; text-decoration:none !important; font-size:11px; font-weight:800; letter-spacing:.8px; text-transform:uppercase; border:1px solid rgba(244,235,221,.7); box-shadow:0 4px 12px rgba(0,0,0,.18); transition:transform .2s ease,box-shadow .2s ease,background .2s ease; }
.nav-live:hover { transform:translateY(-2px); background:#F4EBDD; box-shadow:0 7px 17px rgba(0,0,0,.25); }
.pixel-cat { width:92px; height:55px; flex:0 0 92px; object-fit:contain; image-rendering:pixelated; display:block; }

.nav-links { display:flex; flex-wrap:wrap; justify-content:center; gap:22px; font-size:11px; color:#eadcc9; }
.nav-tag { border:1px solid rgba(244,235,221,.65); border-radius:22px; padding:7px 13px; font-size:11px; }
.hero {
  position:relative; overflow:hidden; min-height:245px; padding:38px 42px;
  border-radius:23px; color:var(--ink); margin-bottom:22px;
  background:linear-gradient(115deg,rgba(233,221,204,.97),rgba(198,179,154,.9));
  border:1px solid rgba(59,19,25,.10); box-shadow:0 8px 24px rgba(40,11,15,.09);
}
.hero h1 { color:var(--tamarind); font-family:'Playfair Display',serif; font-size:48px; font-weight:600; letter-spacing:-.8px; margin:5px 0 10px; }
.hero p { color:var(--muted); font-size:14px; max-width:650px; }
.hero-kicker { color:var(--rubine); font-size:10px; font-weight:700; letter-spacing:2px; text-transform:uppercase; }
.section-title { font-family:'Playfair Display',serif; font-size:25px; font-weight:600; color:var(--tamarind); margin:20px 0 13px; }
.info-card,.feature-card {
  background:var(--cream); border:1px solid rgba(59,19,25,.13); border-radius:18px;
  box-shadow:0 6px 17px rgba(40,11,15,.08);
}
.info-card { padding:19px; min-height:112px; }
.info-card h3 { font-size:12px; color:var(--boho); margin:0 0 10px; letter-spacing:.5px; }
.info-card p { color:var(--tamarind); font-weight:600; font-size:17px; margin:0; }
.feature-card { padding:18px; margin-bottom:13px; }
.feature-card h3 { color:var(--tamarind) !important; font-family:'Playfair Display',serif; }
.feature-card p { color:var(--muted) !important; }
.info-card,.feature-card,.video-box {
  animation:panelFloat 5.2s ease-in-out infinite;
  transition:transform .35s ease, box-shadow .35s ease; will-change:transform;
}
/* Staggered timing makes every panel move gently, not in sync. */
.info-card:nth-of-type(2),.feature-card:nth-of-type(2),.feature-card:nth-of-type(5) { animation-delay:.35s; }
.info-card:nth-of-type(3),.feature-card:nth-of-type(3),.feature-card:nth-of-type(6) { animation-delay:.7s; }
.info-card:nth-of-type(4),.feature-card:nth-of-type(4),.feature-card:nth-of-type(7) { animation-delay:1.05s; }
.site-nav {
  animation:navSettle .8s ease-out both, navFloat 6.2s ease-in-out 0.8s infinite;
  will-change:transform;
}
.hero {
  animation:heroAppear .9s ease-out both, heroFloat 7s ease-in-out 0.9s infinite;
  will-change:transform;
}
@keyframes navSettle { from { opacity:0; transform:translateY(-12px); } to { opacity:1; transform:translateY(0); } }
@keyframes navFloat { 0%,100% { transform:translateY(0); } 50% { transform:translateY(-3px); } }
@keyframes heroAppear { from { opacity:0; transform:translateY(16px); } to { opacity:1; transform:translateY(0); } }
@keyframes heroFloat { 0%,100% { transform:translateY(0); } 50% { transform:translateY(-5px); } }
.info-card:hover,.feature-card:hover,.video-box:hover {
  transform:translateY(-5px); box-shadow:0 15px 28px rgba(40,11,15,.15); animation-play-state:paused;
}
@keyframes panelFloat { 0%,100% { transform:translateY(0); } 50% { transform:translateY(-4px); } }
.footer { text-align:center; color:var(--boho); padding:24px; font-size:11px; letter-spacing:.7px; }
.stButton button { border-radius:24px; border:1px solid var(--tamarind); background:var(--tamarind); color:var(--cream); font-weight:600; transition:transform .2s ease,box-shadow .2s ease; box-shadow:0 4px 12px rgba(40,11,15,.14); }
.stButton button:hover { transform:translateY(-2px); background:var(--rubine); border-color:var(--rubine); color:#fff; box-shadow:0 8px 18px rgba(40,11,15,.18); }
@media (max-width:760px) {
  .block-container { margin:8px auto; padding:14px; border-width:4px; }
  .site-nav { padding:12px 15px; }
  .nav-links { display:none; }
  .site-brand { font-size:20px; letter-spacing:1px; }
  .pixel-cat { width:66px; height:44px; flex-basis:66px; }
  .nav-live { padding:9px 12px; font-size:9px; }
  .hero { min-height:210px; padding:26px 22px; }
  .hero h1 { font-size:38px; }
}
@media (prefers-reduced-motion:reduce) { *,*::before,*::after { animation:none !important; transition:none !important; } }
</style>
""", unsafe_allow_html=True)

# ---------------- HEADER ----------------

st.markdown("""
<div class="site-nav">
  <div class="site-brand">
    <img class="pixel-cat" src="data:image/gif;base64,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" alt="Pixel cat running animation">
    <span>CΩDΣ CRΣLI</span>
  </div>
  <a class="nav-live" href="#live-camera" onclick="document.getElementById('live-camera').scrollIntoView({behavior:'smooth', block:'start'}); return false;">Live Camera&nbsp; ↘</a>
</div>
<div class="hero">
  <div class="hero-kicker">Communication without barriers</div>
  <h1>Every gesture<br>has a voice.</h1>
  <p>Meet Signify — a thoughtful sign language translator that turns hand gestures into clear text and speech, in real time.</p>
  <p><b>See the sign. Understand the message. Connect with everyone.</b></p>
</div>
""", unsafe_allow_html=True)

# ---------------- INTRODUCTION ----------------

st.markdown("""
<div class="section-title">Welcome to Sign Language Translator</div>
""", unsafe_allow_html=True)

st.write(
    "Our intelligent system recognizes hand gestures through "
    "your webcam and converts them into meaningful text and speech "
    "in real time."
)

st.markdown("""
<div class="feature-card" style="display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap;align-items:center;">
  <div><small style="color:#7B694E;">YOUR ACCESSIBILITY TOOLKIT</small><br><b style="font-family:'Playfair Display',serif;color:#3B1319;font-size:19px;">A simpler way to connect</b></div>
  <div style="display:flex;gap:26px;flex-wrap:wrap;">
    <div><b style="color:#3B1319;">01</b><br><small style="color:#765F50;">Capture</small></div>
    <div><b style="color:#3B1319;">02</b><br><small style="color:#765F50;">Translate</small></div>
    <div><b style="color:#3B1319;">03</b><br><small style="color:#765F50;">Speak</small></div>
  </div>
</div>
""", unsafe_allow_html=True)

# ---------------- FEATURES ----------------

c1, c2, c3 = st.columns(3)

with c1:
    st.markdown("""
    <div class="info-card">
        <h3>01 · AI Recognition</h3>
        <p>Real-time hand tracking</p>
    </div>
    """, unsafe_allow_html=True)

with c2:
    st.markdown("""
    <div class="info-card">
        <h3>02 · Translation</h3>
        <p>Gesture to Text</p>
    </div>
    """, unsafe_allow_html=True)

with c3:
    st.markdown("""
    <div class="info-card">
        <h3>03 · Voice Output</h3>
        <p>Text to Speech</p>
    </div>
    """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ---------------- MAIN CONTENT ----------------

left, right = st.columns([1.25, 1], gap="large")

MODEL_FILE = "model.npz"

PHRASES = {
    "HELLO": "Hello",
    "YES": "Yes",
    "NO": "No",
    "HELP": "I need help",
    "WATER": "I need water",
    "THANKS": "Thank you",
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

        clips[phrase] = (
            "data:audio/mp3;base64,"
            + base64.b64encode(mp3_fp.getvalue()).decode()
        )

    return json.dumps(clips)

# ---------------- CAMERA INTERFACE ----------------

with left:

    st.markdown('<div id="live-camera" class="section-title">Live Translation Studio</div>',
                unsafe_allow_html=True)

    st.markdown("""
    <div class="feature-card">
        <h3>📷 Camera & Gesture Detection</h3>
        <p style="color:#617482;">
        Position your hand clearly in front of the camera.
        Hold a trained sign steady for recognition.
        </p>
    </div>
    """, unsafe_allow_html=True)

    try:
        model_json = load_model_json()
        audio_json = make_audio_clips()

        html_code = f"""
        <!DOCTYPE html>
        <html>
        <head>
        <style>
        body {{
            margin:0;
            font-family:'DM Sans',Arial,sans-serif;
            background:transparent;
            color:#29475c;
            text-align:center;
        }}

        .video-box {{
            position:relative;
            width:100%;
            border-radius:18px;
            overflow:hidden;
            background:#3B1319;
            border:3px solid #8D3A3C;
            box-shadow:0 12px 30px rgba(40,11,15,.20);
            animation:cameraFloat 5.4s ease-in-out infinite;
            transition:box-shadow .3s ease, transform .3s ease;
        }}

        video {{
            display:none;
        }}

        @keyframes cameraFloat {{
            0%,100% {{ transform:translateY(0); }}
            50% {{ transform:translateY(-5px); }}
        }}
        .video-box:hover {{ transform:translateY(-5px); box-shadow:0 18px 34px rgba(40,11,15,.24); }}

        canvas {{
            width:100%;
            height:auto;
            display:block;
        }}

        .controls {{
            display:flex;
            flex-wrap:wrap;
            justify-content:center;
            gap:9px;
            margin-top:15px;
        }}

        button {{
            padding:12px 18px;
            border:1px solid #C6B39A;
            border-radius:11px;
            font-size:13px;
            font-weight:600;
            cursor:pointer;
            box-shadow:0 4px 12px rgba(40,11,15,.16);
            transition:transform .2s ease, box-shadow .2s ease, filter .2s ease;
        }}
        button:hover {{ transform:translateY(-2px); filter:brightness(1.04); box-shadow:0 8px 18px rgba(40,11,15,.22); }}
        .start {{ background:#3B1319; color:#F4EBDD; }}
        .stop {{ background:#8D3A3C; color:white; }}
        .speak {{ background:#7B694E; color:#F4EBDD; }}
        .undo {{ background:#8D3A3C; color:white; }}
        .clear {{ background:#C6B39A; color:#280B0F; }}
        #status {{ margin-top:13px; color:#7B694E; font-size:13px; }}
        @media (prefers-reduced-motion: reduce) {{ button {{ transition:none; }} }}
        </style>
        </head>

        <body>

        <div class="video-box">
            <video id="input_video" playsinline autoplay muted></video>
            <canvas id="output_canvas" width="640" height="480"></canvas>
        </div>

        <div id="status">Loading AI hand tracker...</div>

        <div class="controls">
            <button id="camToggleBtn" class="start"
                onclick="toggleCam()">Start Camera</button>

            <button class="speak" onclick="speakSentence()">
                🔊 Speak
            </button>

            <button class="undo" onclick="undoLast()">
                ↩ Undo
            </button>

            <button class="clear" onclick="clearAll()">
                ✕ Clear
            </button>
        </div>

        <audio id="player"></audio>

        <script>

        const CDN_BASE = "https://cdn.jsdelivr.net/npm/@mediapipe";

        function loadScript(src) {{
            return new Promise((resolve,reject)=>{{
                const s=document.createElement("script");
                s.src=src;
                s.crossOrigin="anonymous";
                s.onload=resolve;
                s.onerror=reject;
                document.head.appendChild(s);
            }});
        }}

        const MODEL={model_json};
        const AUDIO_CLIPS={audio_json};
        const K=Math.min(7,MODEL.X.length);
        const CONF_MIN=0.70;
        const WINDOW=12;
        const MIN_VOTES=0.75;
        const HOLD_MS=800;

        const PHRASES={json.dumps(PHRASES)};

        let sentence=[];
        let hist=[];
        let candidate=null;
        let since=0;
        let lastAccepted=null;
        let running=false;
        let hands=null;

        const player=document.getElementById("player");
        const videoEl=document.getElementById("input_video");
        const canvasEl=document.getElementById("output_canvas");
        const ctx=canvasEl.getContext("2d");
        const toggleBtn=document.getElementById("camToggleBtn");

        function playQueue(phrases) {{
            if(!phrases.length)return;

            let i=0;

            function playNext() {{
                if(i>=phrases.length)return;

                const src=AUDIO_CLIPS[phrases[i++]];
                if(!src){{playNext();return;}}

                player.src=src;
                player.onended=playNext;

                player.play().catch(err=>{{
                    document.getElementById("status").innerText=
                    "Audio notice: "+err.message;
                }});
            }}

            playNext();
        }}

        function extractFeatures(landmarks) {{
            const wx=landmarks[0].x;
            const wy=landmarks[0].y;
            const wz=landmarks[0].z;

            const pts=landmarks.map(p=>[
                p.x-wx,p.y-wy,p.z-wz
            ]);

            const scale=Math.hypot(
                pts[9][0],pts[9][1],pts[9][2]
            );

            const flat=[];

            for(let i=0;i<21;i++) {{
                flat.push(scale>1e-6?pts[i][0]/scale:pts[i][0]);
                flat.push(scale>1e-6?pts[i][1]/scale:pts[i][1]);
                flat.push(scale>1e-6?pts[i][2]/scale:pts[i][2]);
            }}

            return flat;
        }}

        function predictSign(feat) {{
            const dists=MODEL.X.map((row,idx)=>{{
                let sum=0;

                for(let j=0;j<63;j++) {{
                    const diff=row[j]-feat[j];
                    sum+=diff*diff;
                }}

                return {{d:sum,label:MODEL.y[idx]}};
            }});

            dists.sort((a,b)=>a.d-b.d);

            const counts={{}};
            let bestLabel=null;
            let bestCount=0;

            for(let i=0;i<K;i++) {{
                const lbl=dists[i].label;
                counts[lbl]=(counts[lbl]||0)+1;

                if(counts[lbl]>bestCount) {{
                    bestCount=counts[lbl];
                    bestLabel=lbl;
                }}
            }}

            return {{label:bestLabel,conf:bestCount/K}};
        }}

        function smoothLabel(label) {{
            hist.push(label);

            if(hist.length>WINDOW)hist.shift();

            const counts={{}};
            let top=null;
            let topCount=0;

            for(const item of hist) {{
                const key=item===null?"__NONE__":item;
                counts[key]=(counts[key]||0)+1;

                if(counts[key]>topCount) {{
                    topCount=counts[key];
                    top=item;
                }}
            }}

            if(top===null) {{
                candidate=null;
                lastAccepted=null;
                return null;
            }}

            if(topCount<MIN_VOTES*WINDOW) {{
                candidate=null;
                return null;
            }}

            const now=performance.now();

            if(top!==candidate) {{
                candidate=top;
                since=now;
                return null;
            }}

            if(top!==lastAccepted&&(now-since)>=HOLD_MS) {{
                lastAccepted=top;
                return top;
            }}

            return null;
        }}

        async function setupMediaPipe() {{
            try {{
                await loadScript(CDN_BASE+"/drawing_utils/drawing_utils.js");
                await loadScript(CDN_BASE+"/hands/hands.js");

                hands=new Hands({{
                    locateFile:file=>CDN_BASE+"/hands/"+file
                }});

                hands.setOptions({{
                    maxNumHands:1,
                    modelComplexity:1,
                    minDetectionConfidence:0.6,
                    minTrackingConfidence:0.6
                }});

                hands.onResults(results=>{{
                    if(!running)return;

                    ctx.save();
                    ctx.clearRect(0,0,640,480);

                    ctx.translate(640,0);
                    ctx.scale(-1,1);

                    ctx.drawImage(results.image,0,0,640,480);

                    let detected=null;

                    if(results.multiHandLandmarks &&
                       results.multiHandLandmarks.length>0) {{

                        const hand=results.multiHandLandmarks[0];

                        drawConnectors(
                            ctx,hand,HAND_CONNECTIONS,
                            {{color:"#C6B39A",lineWidth:3}}
                        );

                        drawLandmarks(
                            ctx,hand,
                            {{color:"#8D3A3C",lineWidth:1,radius:4}}
                        );

                        const res=predictSign(extractFeatures(hand));

                        if(res.conf>=CONF_MIN)detected=res.label;
                    }}

                    ctx.restore();

                    const accepted=smoothLabel(detected);

                    if(accepted) {{
                        const phrase=PHRASES[accepted]||accepted;
                        sentence.push(phrase);
                        playQueue([phrase]);
                    }}

                    ctx.fillStyle="rgba(10,20,40,0.8)";
                    ctx.fillRect(0,425,640,55);

                    ctx.fillStyle="white";
                    ctx.font="bold 23px Arial";
                    ctx.fillText(
                        sentence.join(" ").slice(-42),15,460
                    );

                    ctx.fillStyle="#00FFAA";
                    ctx.font="bold 20px Arial";
                    ctx.fillText("Seeing: "+(detected||"None"),15,35);
                }});

                document.getElementById("status").innerText=
                    "Ready! Click Start Camera.";

            }} catch(e) {{
                document.getElementById("status").innerText=
                    "Script loading error: "+e.message;
            }}
        }}

        setupMediaPipe();

        async function processLoop() {{
            if(!running)return;

            if(videoEl.readyState>=2&&hands) {{
                try {{
                    await hands.send({{image:videoEl}});
                }} catch(e) {{
                    document.getElementById("status").innerText=
                        "Tracking error: "+e.message;
                }}
            }}

            if(running)requestAnimationFrame(processLoop);
        }}

        function toggleCam() {{
            running?stopCam():startCam();
        }}

        async function startCam() {{
            if(running)return;

            if(!hands) {{
                document.getElementById("status").innerText=
                    "AI tracker loading. Please wait.";
                return;
            }}

            try {{
                document.getElementById("status").innerText=
                    "Requesting camera access...";

                const stream=await navigator.mediaDevices.getUserMedia({{
                    video:{{width:640,height:480,facingMode:"user"}},
                    audio:false
                }});

                videoEl.srcObject=stream;
                await videoEl.play();

                running=true;
                toggleBtn.innerText="Stop Camera";
                toggleBtn.className="stop";

                document.getElementById("status").innerText=
                    "Live camera active";

                processLoop();

            }} catch(err) {{
                document.getElementById("status").innerText=
                    "Camera error: "+err.name+" - "+err.message;
            }}
        }}

        function stopCam() {{
            running=false;

            if(videoEl.srcObject) {{
                videoEl.srcObject.getTracks().forEach(t=>t.stop());
                videoEl.srcObject=null;
            }}

            ctx.clearRect(0,0,640,480);

            toggleBtn.innerText="Start Camera";
            toggleBtn.className="start";

            document.getElementById("status").innerText=
                "Camera stopped";
        }}

        function speakSentence() {{
            if(sentence.length)playQueue(sentence);
        }}

        function undoLast() {{
            sentence.pop();
        }}

        function clearAll() {{
            sentence=[];
            hist=[];
            candidate=null;
            lastAccepted=null;
            since=0;
            ctx.clearRect(0,0,640,480);
        }}

        </script>
        </body>
        </html>
        """

        components.html(html_code, height=610, scrolling=False)

    except Exception as e:
        st.error(f"Unable to load project: {e}")

# ---------------- RIGHT PANEL ----------------

with right:

    st.markdown('<div class="section-title">How It Works</div>',
                unsafe_allow_html=True)

    steps = [
        ("📷", "Capture", "Camera captures your hand gestures."),
        ("🧠", "Recognize", "AI identifies the hand landmarks."),
        ("📝", "Translate", "KNN predicts the corresponding sign."),
        ("🔊", "Speak", "The recognized phrase is converted into speech.")
    ]

    for icon, title, desc in steps:
        st.markdown(f"""
        <div class="feature-card">
            <h3 style="color:#527b9b;">{icon} &nbsp; {title}</h3>
            <p style="color:#617482;font-size:13px;">{desc}</p>
        </div>
        """, unsafe_allow_html=True)

    st.markdown('<div class="section-title">Supported Gestures</div>',
                unsafe_allow_html=True)

    for sign, meaning in PHRASES.items():
        st.markdown(f"""
        <div class="feature-card" style="padding:12px 16px;">
            <b style="color:#527b9b;">{sign}</b>
            <span style="float:right;color:#64748B;">{meaning}</span>
        </div>
        """, unsafe_allow_html=True)

# ---------------- FOOTER ----------------

st.markdown("""
<div class="footer">
    SIGNIFY · AI-POWERED SIGN LANGUAGE TRANSLATOR<br>
    Making communication accessible for everyone.
</div>
""", unsafe_allow_html=True)
