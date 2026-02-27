from flask import Flask, render_template, jsonify
import firebase_admin
from firebase_admin import credentials, db
import time
import threading
import pyttsx3
from groq import Groq

# Initialize Flask App
app = Flask(__name__)

# Firebase Initialization
cred = credentials.Certificate("serviceAccountKey.json")
firebase_admin.initialize_app(cred, {
    "databaseURL": "https://aqiproject-999cb-default-rtdb.firebaseio.com/"
})

# Groq API Configuration
client = Groq(api_key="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")  # Replace with actual key
GROQ_MODEL = "llama-3.3-70b-versatile"

# Initialize Text-to-Speech Engine
tts_engine = pyttsx3.init()
tts_engine.setProperty('rate', 150)

# Global Variables
latest_data = {"pm25": 0, "pm10": 0, "temperature": 0, "humidity": 0, "air_quality": "Unknown", "precautions": ""}

def fetch_sensor_data():
    ref_pm25 = db.reference("/AQI/PM2_5")  
    ref_pm10 = db.reference("/AQI/PM10")  
    ref_temp = db.reference("/AQI/Temperature")
    ref_humidity = db.reference("/AQI/Humidity")
    
    pm25_value = ref_pm25.get()
    pm10_value = ref_pm10.get()
    temp_value = ref_temp.get()
    humidity_value = ref_humidity.get()
    
    return float(pm25_value or 0), float(pm10_value or 0), float(temp_value or 0), float(humidity_value or 0)

def determine_air_quality(pm25, pm10):
    return "Unhealthy" if pm25 > 150 or pm10 > 150 else "Healthy"

def get_precautions_from_groq(air_quality):
    prompt = f"The air quality is {air_quality}. Provide health precautions."
    try:
        completion = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {"role": "system", "content": "You provide air quality precautions in 20 words."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=200,
            top_p=1
        )
        return completion.choices[0].message.content.strip()
    except Exception as e:
        return "Error fetching precautions."

def speak(text):
    tts_engine.say(text)
    tts_engine.runAndWait()

def monitor_aqi():
    global latest_data
    while True:
        pm25, pm10, temp, humidity = fetch_sensor_data()
        air_quality = determine_air_quality(pm25, pm10)
        latest_data.update({"pm25": pm25, "pm10": pm10, "temperature": temp, "humidity": humidity, "air_quality": air_quality})
        time.sleep(10)

# Start AQI Monitoring Thread
threading.Thread(target=monitor_aqi, daemon=True).start()

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/data")
def get_data():
    return jsonify(latest_data)

@app.route("/status")
def check_status():
    latest_data["precautions"] = get_precautions_from_groq(latest_data["air_quality"])
    speak(latest_data["precautions"])
    return jsonify({"precautions": latest_data["precautions"]})

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)