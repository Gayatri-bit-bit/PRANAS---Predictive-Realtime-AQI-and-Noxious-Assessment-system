import firebase_admin
from firebase_admin import credentials, db
import time
import pyttsx3  # For speech response
import speech_recognition as sr  # For speech input
from groq import Groq  # ✅ Using Groq SDK

# ✅ Initialize Firebase
cred = credentials.Certificate("serviceAccountKey.json")  # Update with actual filename
firebase_admin.initialize_app(cred, {
    "databaseURL": "https://aqiproject-999cb-default-rtdb.firebaseio.com/"
})

# ✅ Groq API Configuration
client = Groq(api_key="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")  # 🔴 Replace with your actual API Key
GROQ_MODEL = "llama-3.3-70b-versatile"  # Ensure this is the correct model

# ✅ Initialize text-to-speech engine
tts_engine = pyttsx3.init()
tts_engine.setProperty('rate', 150)  # Adjust speed if necessary

# ✅ Initialize speech recognition
recognizer = sr.Recognizer()
mic = sr.Microphone()

def fetch_pm_data():
    """Fetch the latest PM2.5 and PM10 values from Firebase."""
    ref_pm25 = db.reference("/AQI/PM2_5")  
    ref_pm10 = db.reference("/AQI/PM10")  

    pm25_value = ref_pm25.get()
    pm10_value = ref_pm10.get()

    if pm25_value is None or pm10_value is None:
        print("Error: PM2.5 or PM10 data missing from Firebase.")
        return None, None
    
    return float(pm25_value), float(pm10_value)

def get_precautions_from_groq(air_quality):
    """Get health precautions from Groq LLM based on air quality."""
    prompt = f"The air quality is {air_quality}. Provide health precautions."

    try:
        completion = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {"role": "system", "content": "Your name is pranas and you provide health precautions and indications about air quality in 20 words based on prediction as healthy/unhealthy."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=200,
            top_p=1,
            stream=True
        )

        response_text = ""
        for chunk in completion:
            text_chunk = chunk.choices[0].delta.content or ""
            response_text += text_chunk
            print(text_chunk, end="")  # Stream output to console
        
        return response_text.strip()

    except Exception as e:
        print(f"❌ Groq API request failed: {e}")
        return "Failed to fetch precautions from Groq."

def speak(text):
    """Convert text to speech using pyttsx3."""
    print("\n🔊 Speaking:", text)  # Display output in console
    tts_engine.say(text)
    tts_engine.runAndWait()

def listen_for_wake_word():
    """Listen for the wake word 'status' using speech recognition."""
    with mic as source:
        recognizer.adjust_for_ambient_noise(source)
        print("🎤 Listening for the wake word 'status'...")
        try:
            audio = recognizer.listen(source, timeout=5)  # Listen for up to 5 seconds
            command = recognizer.recognize_google(audio).lower()
            print(f"🎙️ You said: {command}")
            return "status" in command  # Check for the wake word
        except sr.UnknownValueError:
            print("❌ Could not understand audio.")
            return False
        except sr.RequestError:
            print("❌ Speech recognition service unavailable.")
            return False
        except Exception as e:
            print(f"⚠️ Error: {e}")
            return False

def determine_air_quality(pm25_value, pm10_value):
    """Determine air quality based on threshold values."""
    return "Unhealthy" if pm25_value > 100 or pm10_value > 100 else "Healthy"

# ✅ Run continuous predictions & respond when wake word "status" is spoken
print("\n🌍 Real-time Air Quality Monitoring Started...\n")
while True:
    pm25_value, pm10_value = fetch_pm_data()
    if pm25_value is not None and pm10_value is not None:
        air_quality_status = determine_air_quality(pm25_value, pm10_value)
        print(f"🌍 PM2.5: {pm25_value} µg/m³ | PM10: {pm10_value} µg/m³ | Predicted Air Quality: {air_quality_status}")
        
        if listen_for_wake_word():  # Now listening for "status"
            precautions = get_precautions_from_groq(air_quality_status)
            speak(precautions)  # 🔊 Speak the response
    
    time.sleep(20)  # Wait for 20 seconds before next prediction
