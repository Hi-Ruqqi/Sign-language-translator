"""Sign Language Translator - single file version (no scikit-learn needed).

Usage (run in the VS Code terminal):
  python sign.py test            check the camera and hand skeleton
  python sign.py collect HELLO   record samples of one sign (SPACE start/stop, Q quit)
  python sign.py train           learn from data/signs.csv and test accuracy
  python sign.py run             live translator (S speak, C clear, BACKSPACE undo, Q quit)
"""
import csv
import os
import queue
import sys
import threading
import time
from collections import Counter, deque

import cv2
import mediapipe as mp
import numpy as np

CAMERA_INDEX = 0            # your camera is number 0
DATA_FILE = 'data/signs.csv'
MODEL_FILE = 'model.npz'
K = 7                       # neighbours that vote
CONF_MIN = 0.70             # share of neighbours that must agree
WINDOW, MIN_VOTES, HOLD = 12, 0.75, 0.8   # smoothing: frames, agreement, seconds held

# label you record  ->  phrase shown and spoken (labels must match what you record)
PHRASES = {
    'HELLO': 'Hello',
    'YES': 'Yes',
    'NO': 'No',
    'HELP': 'I need help',
    'WATER': 'I need water',
    'THANKS': 'Thank you',
}

mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils


def make_hands():
    return mp_hands.Hands(max_num_hands=1,
                          min_detection_confidence=0.6,
                          min_tracking_confidence=0.6)


def open_camera():
    return cv2.VideoCapture(CAMERA_INDEX, cv2.CAP_DSHOW)


def features(hand):
    """21 landmarks -> 63 numbers that ignore hand position and size."""
    pts = np.array([[p.x, p.y, p.z] for p in hand.landmark], dtype=np.float32)
    pts -= pts[0]                      # wrist becomes the origin
    scale = np.linalg.norm(pts[9])     # wrist to middle-finger knuckle
    if scale > 1e-6:
        pts /= scale
    return pts.flatten()


class Model:
    """Nearest-neighbour recogniser: the K most similar recorded samples vote."""

    def __init__(self, X, y, k=K):
        self.X, self.y, self.k = X, y, min(k, len(X) - 1)

    def predict(self, f):
        d = np.linalg.norm(self.X - f, axis=1)
        idx = np.argpartition(d, self.k)[:self.k]
        label, n = Counter(self.y[idx].tolist()).most_common(1)[0]
        return str(label), n / self.k


def load_data():
    labels, rows = [], []
    with open(DATA_FILE, newline='') as f:
        for r in csv.reader(f):
            if len(r) == 64:
                labels.append(r[0])
                rows.append([float(v) for v in r[1:]])
    return np.array(rows, dtype=np.float32), np.array(labels)


def test():
    cap = open_camera()
    with make_hands() as hands:
        while cap.isOpened():
            ok, frame = cap.read()
            if not ok:
                print('Camera not working.')
                break
            frame = cv2.flip(frame, 1)
            res = hands.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            if res.multi_hand_landmarks:
                for h in res.multi_hand_landmarks:
                    mp_draw.draw_landmarks(frame, h, mp_hands.HAND_CONNECTIONS)
            cv2.imshow('Camera test (Q to quit)', frame)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
    cap.release()
    cv2.destroyAllWindows()


def collect(label):
    label = label.upper()
    os.makedirs('data', exist_ok=True)
    cap = open_camera()
    recording, count = False, 0
    with make_hands() as hands, open(DATA_FILE, 'a', newline='') as f:
        writer = csv.writer(f)
        while cap.isOpened():
            ok, frame = cap.read()
            if not ok:
                break
            frame = cv2.flip(frame, 1)
            res = hands.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            if res.multi_hand_landmarks:
                hand = res.multi_hand_landmarks[0]
                mp_draw.draw_landmarks(frame, hand, mp_hands.HAND_CONNECTIONS)
                if recording:
                    writer.writerow([label, *features(hand)])
                    count += 1
            state = 'RECORDING' if recording else 'paused (SPACE to start)'
            cv2.putText(frame, f'{label} | {state} | samples: {count}', (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            cv2.imshow('Collect (SPACE start/stop, Q quit)', frame)
            key = cv2.waitKey(1) & 0xFF
            if key == ord(' '):
                recording = not recording
            elif key == ord('q'):
                break
    cap.release()
    cv2.destroyAllWindows()
    print(f'Saved {count} samples for {label}.')


def train():
    if not os.path.exists(DATA_FILE):
        print('No data yet. Record signs first: python sign.py collect HELLO')
        return
    X, y = load_data()
    classes = sorted(set(y.tolist()))
    print('Samples per sign:')
    for c in classes:
        print(f'  {c}: {int((y == c).sum())}')
    if len(classes) < 2:
        print('Record at least 2 different signs first.')
        return

    # keep 20% of each sign aside to test on
    rng = np.random.default_rng(42)
    tr, te = [], []
    for c in classes:
        idx = np.where(y == c)[0]
        rng.shuffle(idx)
        cut = int(0.8 * len(idx))
        tr += idx[:cut].tolist()
        te += idx[cut:].tolist()
    model = Model(X[tr], y[tr])

    index = {c: i for i, c in enumerate(classes)}
    cm = np.zeros((len(classes), len(classes)), dtype=int)
    for i in te:
        pred, _ = model.predict(X[i])
        cm[index[y[i]], index[pred]] += 1

    print('\nAccuracy per sign:')
    for c in classes:
        row = cm[index[c]]
        print(f'  {c}: {100 * row[index[c]] / max(row.sum(), 1):.0f}%')
    print(f'Overall: {100 * np.trace(cm) / max(cm.sum(), 1):.0f}%')
    print('\nConfusion matrix (rows = real sign, columns = predicted):')
    print('Order:', classes)
    print(cm)
    print('Note: this score is optimistic. Test with other people for the real accuracy.')

    np.savez(MODEL_FILE, X=X, y=y)
    print(f'\nSaved to {MODEL_FILE}. Now run: python sign.py run')


class Speaker:
    """Speaks in a background thread so the video never freezes."""

    def __init__(self):
        self.q = queue.Queue()
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        import pyttsx3
        engine = pyttsx3.init()
        engine.setProperty('rate', 160)
        while True:
            engine.say(self.q.get())
            engine.runAndWait()

    def say(self, text):
        self.q.put(text)


class Smoother:
    """Turns noisy per-frame predictions into accepted signs."""

    def __init__(self):
        self.hist = deque(maxlen=WINDOW)
        self.candidate, self.since, self.last = None, 0.0, None

    def update(self, label):          # label is None when no hand or low confidence
        self.hist.append(label)
        top, n = Counter(self.hist).most_common(1)[0]
        if top is None:
            self.candidate, self.last = None, None   # hand lowered: sign can repeat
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


def run():
    if not os.path.exists(MODEL_FILE):
        print('No model yet. Run: python sign.py train')
        return
    data = np.load(MODEL_FILE)
    model = Model(data['X'], data['y'])
    speaker, smoother = Speaker(), Smoother()
    sentence = []
    cap = open_camera()
    with make_hands() as hands:
        while cap.isOpened():
            ok, frame = cap.read()
            if not ok:
                break
            frame = cv2.flip(frame, 1)
            res = hands.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            label = None
            if res.multi_hand_landmarks:
                hand = res.multi_hand_landmarks[0]
                mp_draw.draw_landmarks(frame, hand, mp_hands.HAND_CONNECTIONS)
                guess, conf = model.predict(features(hand))
                if conf >= CONF_MIN:
                    label = guess
            accepted = smoother.update(label)
            if accepted:
                phrase = PHRASES.get(accepted, accepted)
                sentence.append(phrase)
                speaker.say(phrase)

            h, w = frame.shape[:2]
            cv2.rectangle(frame, (0, h - 60), (w, h), (0, 0, 0), -1)
            cv2.putText(frame, ' '.join(sentence)[-45:], (10, h - 20),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2)
            cv2.putText(frame, f'seeing: {label}', (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
            cv2.imshow('Sign Translator (S speak, C clear, Q quit)', frame)
            key = cv2.waitKey(1) & 0xFF
            if key == ord('s') and sentence:
                speaker.say(' '.join(sentence))
            elif key == ord('c'):
                sentence.clear()
            elif key == 8 and sentence:      # Backspace
                sentence.pop()
            elif key == ord('q'):
                break
    cap.release()
    cv2.destroyAllWindows()


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'test':
        test()
    elif cmd == 'collect' and len(sys.argv) > 2:
        collect(sys.argv[2])
    elif cmd == 'train':
        train()
    elif cmd == 'run':
        run()
    else:
        print(__doc__)