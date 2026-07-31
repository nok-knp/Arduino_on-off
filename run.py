from datetime import datetime
import os
import time
import csv
from flask import Flask, jsonify, render_template, request
import google.generativeai as genai
import serial

# ດຶງ API Key ຈາກໄຟລ໌ config.py
from config import GEMINI_API_KEY

app = Flask(__name__, template_folder="templates")

# ຕັ້ງຄ່າ AI ໂດຍໃຊ້ Key ຈາກ config.py
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel("gemini-3.1-flash-lite")

# ຊື່ໄຟລ໌ CSV ສຳລັບບັນທຶກປະຫວັດ
CSV_FILE = "log.csv"

def init_csv():
    """ ສ້າງໄຟລ໌ CSV ພ້ອມ Header ຖ້າຫາກຍັງບໍ່ມີ """
    if not os.path.exists(CSV_FILE):
        with open(CSV_FILE, mode="w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["Timestamp", "Action", "AI_Reply", "Status"])

init_csv()

def log_to_csv(action, ai_reply, status):
    """ ຟັງຊັນບັນທຶກຂໍ້ມູນລົງ CSV """
    with open(CSV_FILE, mode="a", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([datetime.now().strftime("%Y-%m-%d %H:%M:%S"), action, ai_reply, status])

def send_to_arduino(command):
    try:
        # ປັບ COM Port ໃຫ້ແທດເໝາະກັບເຄື່ອງຂອງທ່ານ
        ser = serial.Serial('COM5', 9600, timeout=1)
        time.sleep(2)
        ser.write(f"{command}\n".encode())
        ser.close()
        return True
    except:
        return False

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/dashboard")
def dashboard():
    """ ໜ້າ Dashboard ສະແດງປະຫວັດຈາກ CSV """
    logs = []
    if os.path.exists(CSV_FILE):
        with open(CSV_FILE, mode="r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            logs = list(reader)
    logs.reverse() # ກັບລຳດັບໃຫ້ລາຍການຫຼ້າສຸດຂຶ້ນເທິງສຸດ
    return render_template("dashboard.html", logs=logs)

@app.route("/api/control", methods=["POST"])
def api_control():
    user_input = request.json.get("action", "")
    
    # ປັບປຸງ Prompt ໃຫ້ AI ເຂົ້າໃຈຄຳສຳນວນພາສາລາວທີ່ຫຼากหลาย
    prompt = (
        f"User input: '{user_input}'. "
        "ເຈົ້າແມ່ນ AI ຜູ້ຊ່ວຍຄວບຄຸມອຸປະກອນ Smart Home ພາສາລາວ. "
        "ໃຫ້ວິເຄາະເຈດຕະນາຂອງຜູ້ໃຊ້:"
        "1. ຖ້າຜູ້ໃຊ້ສັ່ງມີເຈດຕະນາ 'ເປີດໄຟ' (ເຊັ່ນ: ເປີດໄຟ, ເປີດໃຫ້ແດ່, ເປີດໃຫ້ລະເດີ້, ຈັດການເປີດໄຟ ຯລຯ) "
        "ໃຫ້ຕອບກັບຂຶ້ນຕົ້ນດ້ວຍ [CMD:ON] ຕາມດ້ວຍຂໍ້ຄວາມຕອບຮັບພາສາລາວທີ່ສຸພາບເປັນມິດ."
        "2. ຖ້າຜູ້ໃຊ້ສັ່ງມີເຈດຕະນາ 'ປິດໄຟ' (ເຊັ່ນ: ປິດໄຟ, ປິດໃຫ້ແດ່, ພໍແລ້ວ ຯລຯ) "
        "ໃຫ້ຕອບກັບຂຶ້ນຕົ້ນດ້ວຍ [CMD:OFF] ຕາມດ້ວຍຂໍ້ຄວາມຕອບຮັບພາສາລາວທີ່ສຸພາບ."
        "3. ຖ້າເປັນການສົນທະນາທຳມະດາ ຫຼື ທັກທາຍ ໃຫ້ຕອບກັບເປັນພາສາລາວປົກກະຕິໂດຍບໍ່ຕ້ອງມີ [CMD]."
    )
    
    response = model.generate_content(prompt)
    ai_text = response.text.strip()
    
    reply = ai_text
    status_arduino = "Idle/Chat"
    is_failed = False  # ຕົວແປສຳລັບກວດສອບສະຖານະຄວາມຜິດພາດ
    
    if "[CMD:ON]" in ai_text:
        success = send_to_arduino("ON")
        reply = ai_text.replace("[CMD:ON]", "").strip()
        
        if success:
            status_arduino = "Success Open"
        else:
            status_arduino = "Failed Open"
            is_failed = True  # ຖ້າສົ່ງຄຳສັ່ງບໍ່ສຳເລັດ ໃຫ້ປ່ຽນຄ່າເປັນ True
            
        log_to_csv(user_input, reply, status_arduino)
        
    elif "[CMD:OFF]" in ai_text:
        success = send_to_arduino("OFF")
        reply = ai_text.replace("[CMD:OFF]", "").strip()
        
        if success:
            status_arduino = "Success Off"
        else:
            status_arduino = "Failed Off"
            is_failed = True  # ຖ້າສົ່ງຄຳສັ່ງບໍ່ສຳເລັດ ໃຫ້ປ່ຽນຄ່າເປັນ True
            
        log_to_csv(user_input, reply, status_arduino)
    else:
        log_to_csv(user_input, reply, "Chat Only")
        
    # ຖ້າເກີດຂໍ້ຜິດພາດໃນການເຊື່ອມຕໍ່ Arduino ໃຫ້ສົ່ງ Status Code 500 ກັບໄປຫາ Frontend
    if is_failed:
        return jsonify({"reply": "ເກີດຂໍ້ຜິດພາດ: ບໍ່ສາມາດເຊື່ອມຕໍ່ກັບອຸປະກອນ Arduino ໄດ້"}), 500
        
    return jsonify({"reply": reply})

if __name__ == "__main__":
    app.run(debug=True)