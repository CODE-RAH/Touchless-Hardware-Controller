# -----------------------------------------------------------
# Code_Rah — Hand Control via Mediapipe + Serial (Animated "در حال شناسایی")
# By: | Code_Rah Project
# -----------------------------------------------------------
import cv2
import mediapipe
from PIL import Image, ImageFont, ImageDraw
import arabic_reshaper
import bidi.algorithm as bidi
import numpy
import serial
import time

# -------------------------------------
port = "COM5"
baud = 115200
ser = serial.Serial(port, baud, timeout=1)
time.sleep(2)
print("✅ ارتباط سریال برقرار شد:", port)

# -------------------------------------
font_fa = r"C:\BKOODB.TTF"



# -------------------------------------
mp_hands = mediapipe.solutions.hands
model = mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.6, min_tracking_confidence=0.6)
pen = mediapipe.solutions.drawing_utils


CAM_URL = "http://192.168.8.16:4747/video"

cap = cv2.VideoCapture(CAM_URL, cv2.CAP_FFMPEG)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1920)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 1080)
cap.set(cv2.CAP_PROP_FPS, 30)

if not cap.isOpened():
    print("❌ اتصال به دوربین برقرار نشد! آدرس یا شبکه را بررسی کن.")
    exit()

print("📷 اتصال به DroidCamX برقرار شد (1080p + AutoFocus فعال)")

last_state = None
stable_counter = 0
STABLE_FRAMES = 3

# شمارنده برای انیمیشن متن
anim_counter = 0
anim_speed = 10  # هر چند فریم یک نقطه تغییر کند

while cap.isOpened():
    s, f = cap.read()
    if not s:
        break

    f = cv2.flip(f, 1)
    f_rgb = cv2.cvtColor(f, cv2.COLOR_BGR2RGB)
    result = model.process(f_rgb)

    t_open = 0
    if result.multi_hand_landmarks:
        for lm_set, info in zip(result.multi_hand_landmarks, result.multi_handedness):
            pen.draw_landmarks(f, lm_set, mp_hands.HAND_CONNECTIONS)
            landmarks = lm_set.landmark
            fingers = [False]*5
            label = info.classification[0].label

            # تشخیص جهت کف/پشت دست
            palm_z = landmarks[9].z
            tip_z = landmarks[12].z
            is_back = (tip_z > palm_z)

            # شست
            if label == "Right":
                if landmarks[4].x < landmarks[3].x:
                    fingers[0] = True
            else:
                if landmarks[4].x > landmarks[3].x:
                    fingers[0] = True

            # بقیه انگشت‌ها
            for i in range(1, 5):
                tip_y = landmarks[(i * 4) + 4].y
                mid_y = landmarks[(i * 4) + 2].y
                if not is_back:
                    if tip_y < mid_y:
                        fingers[i] = True
                else:
                    if tip_y > mid_y:
                        fingers[i] = True

            t_open = fingers.count(True)

    # ---- وضعیت و متن فارسی ----
    if t_open == 5:
        command = "ON"
        f = put_Text_farsi(f, "زنده شد سرورم", (80, 80), (0, 255, 0))
    elif t_open == 2:
        command = "OFF"
        f = put_Text_farsi(f, "جونش گرفتم سرورم", (80, 80), (0, 255, 0))
    else:
        command = None
        # ✨ انیمیشن متن
        anim_counter = (anim_counter + 1) % (anim_speed * 3)
        dots = (anim_counter // anim_speed) + 1  # بین 1 تا 3 نقطه
        anim_text = "در حال شناسایی" + ("." * dots)
        f = put_Text_farsi(f, anim_text, (80, 80), (255, 255, 0))

    # ---- ارسال سریال ----
    if command and command != last_state:
        stable_counter += 1
        if stable_counter >= STABLE_FRAMES:
            ser.write((command + "\n").encode())
            print(f"📡 ارسال شد → {command}")
            last_state = command
            stable_counter = 0
    else:
        stable_counter = 0

    cv2.imshow("Code_Rah Hand", f)
    if cv2.waitKey(1) == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
ser.close()
print("🔚 پایان برنامه")
