import cv2
import numpy as np
import mediapipe as mp

DATA = []
LABELS = []

mp_hands = mp.solutions.hands
hands = mp_hands.Hands(
    max_num_hands=1,
    min_detection_confidence=0.6
)

cap = cv2.VideoCapture(0)

gestures = [
    "HELLO",
    "YES",
    "NO",
    "HELP",
    "WATER",
    "THANKS",
    "HOW_ARE_YOU",
    "HELLO_SIR",
    "HELLO_MAAM",
    "GOOD_MORNING",
    "GOOD_AFTERNOON",
    "TEAM_CODE_CREW"
]

for gesture in gestures:
    input(f"\nShow {gesture} gesture. Press ENTER to collect.")

    count = 0

    while count < 100:
        ret, frame = cap.read()

        if not ret:
            continue

        frame = cv2.flip(frame, 1)

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        result = hands.process(rgb)

        if result.multi_hand_landmarks:
            landmarks = result.multi_hand_landmarks[0].landmark

            wx, wy, wz = (
                landmarks[0].x,
                landmarks[0].y,
                landmarks[0].z
            )

            points = [
                [p.x-wx, p.y-wy, p.z-wz]
                for p in landmarks
            ]

            scale = np.linalg.norm(points[9])

            features = []

            for point in points:
                for value in point:
                    features.append(
                        value / scale if scale > 1e-6 else value
                    )

            DATA.append(features)
            LABELS.append(gesture)

            count += 1

        cv2.putText(
            frame,
            f"{gesture}: {count}/100",
            (20, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0, 255, 0),
            2
        )

        cv2.imshow("Signify Training", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    if count < 100:
        print("Training interrupted.")
        break

cap.release()
cv2.destroyAllWindows()

np.savez(
    "model.npz",
    X=np.array(DATA),
    y=np.array(LABELS)
)

print("Training dataset saved successfully!")
print("Total samples:", len(DATA))