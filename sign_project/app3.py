import time
from collections import Counter, deque

import av
import cv2
import mediapipe as mp
import numpy as np
import streamlit as st
import streamlit.components.v1 as components
from streamlit_webrtc import VideoProcessorBase, webrtc_streamer

st.set_page_config(page_title="Sign Language Translator", layout="centered")
st.title("Sign Language Translator")
st.write("Show a trained sign (`HELLO`, `YES`, `NO`, `HELP`, `WATER`, `THANKS`) to the camera and hold it steady.")

MODEL_FILE = "sign_project/model.npz"
K = 7
CONF_MIN = 0.70
WINDOW, MIN_VOTES, HOLD = 12, 0.75, 0.8

PHRASES = {
    "HELLO": "Hello",
    "YES": "Yes",
    "NO": "No",
    "HELP": "I need help",
    "WATER": "I need water",
    "THANKS": "Thank you",
}

mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils


def features(hand):
    """21 landmarks -> 63 numbers that ignore hand position and size."""
    pts = np.array([[p.x, p.y, p.z] for p in hand.landmark], dtype=np.float32)
    pts -= pts[0]
    scale = np.linalg.norm(pts[9])
    if scale > 1e-6:
        pts /= scale
    return pts.flatten()


class Model:
    """Nearest-neighbour recogniser: the K most similar recorded samples vote."""

    def __init__(self, X, y, k=K):
        self.X, self.y, self.k = X, y, min(k, len(X) - 1)

    def predict(self, f):
        d = np.linalg.norm(self.X - f, axis=1)
        idx = np.argpartition(d, self.k)[: self.k]
        label, n = Counter(self.y[idx].tolist()).most_common(1)[0]
        return str(label), n / self.k


class Smoother:
    """Turns noisy per-frame predictions into accepted signs."""

    def __init__(self):
        self.hist = deque(maxlen=WINDOW)
        self.candidate, self.since, self.last = None, 0.0, None

    def update(self, label):
        self.hist.append(label)
        top, n = Counter(self.hist).most_common(1)[0]
        if top is None:
            self.candidate, self.last = None, None
            return None
        if n < MIN_VOTES * WINDOW:
            self.candidate = None
            return None
        if top != self.candidate:
            self.candidate, self.since = top, time.time()
            return None
        if top != self.last and time.time() - self.since >= HOLD:
            self.last = top
            return top
        return None


@st.cache_resource
def load_resources():
    data = np.load(MODEL_FILE)
    model = Model(data["X"], data["y"])
    hands = mp_hands.Hands(
        max_num_hands=1,
        min_detection_confidence=0.6,
        min_tracking_confidence=0.6,
    )
    return model, hands


model, hands = load_resources()


class SignVideoProcessor(VideoProcessorBase):
    def __init__(self):
        self.smoother = Smoother()
        self.sentence = []

    def recv(self, frame):
        img = frame.to_ndarray(format="bgr24")
        img = cv2.flip(img, 1)

        res = hands.process(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
        label = None

        if res.multi_hand_landmarks:
            hand = res.multi_hand_landmarks[0]
            mp_draw.draw_landmarks(img, hand, mp_hands.HAND_CONNECTIONS)
            guess, conf = model.predict(features(hand))
            if conf >= CONF_MIN:
                label = guess

        accepted = self.smoother.update(label)
        if accepted:
            phrase = PHRASES.get(accepted, accepted)
            self.sentence.append(phrase)

        h, w = img.shape[:2]
        cv2.rectangle(img, (0, h - 60), (w, h), (0, 0, 0), -1)
        cv2.putText(
            img,
            " ".join(self.sentence)[-45:],
            (10, h - 20),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.9,
            (255, 255, 255),
            2,
        )
        cv2.putText(
            img,
            f"seeing: {label}",
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 255, 0),
            2,
        )

        return av.VideoFrame.from_ndarray(img, format="bgr24")


ctx = webrtc_streamer(
    key="sign-translator",
    video_processor_factory=SignVideoProcessor,
    rtc_configuration={"iceServers": [{"urls": ["stun:stun.l." + "google.com:19302"]}]},
    media_stream_constraints={"video": True, "audio": False},
)

col1, col2, col3 = st.columns(3)

with col1:
    if st.button("Speak Sentence") and ctx.video_processor:
        text = " ".join(ctx.video_processor.sentence)
        if text:
            st.info(f"Speaking: **{text}**")
            components.html(
                f"""
                <script>
                    window.speechSynthesis.cancel();
                    const msg = new SpeechSynthesisUtterance({text!r});
                    window.speechSynthesis.speak(msg);
                </script>
                """,
                height=0,
            )

with col2:
    if st.button("Undo Last") and ctx.video_processor:
        if ctx.video_processor.sentence:
            ctx.video_processor.sentence.pop()

with col3:
    if st.button("Clear All") and ctx.video_processor:
        ctx.video_processor.sentence.clear()
       
