#include <SoftwareSerial.h>
#include <DHT.h>
#include <ESP8266WiFi.h>
#include <FirebaseESP8266.h>

// WiFi Credentials
#define WIFI_SSID "GVS"
#define WIFI_PASSWORD "12345678"

// Firebase Configuration
#define DATABASE_URL "https://aqiproject-999cb-default-rtdb.firebaseio.com/"
#define DATABASE_SECRET "fBgrmnqumDvkpGfxWm5PxjK0Jr4kcN3L6x9Smdto"

// Define Pins
#define ON_Board_LED 2  // Onboard LED
#define SDS_RX 14        // RX pin for SDS011
#define SDS_TX 12        // TX pin for SDS011
#define DHTPIN 4         // Pin where the DHT sensor is connected
#define DHTTYPE DHT11    // DHT sensor type
#define RELAY_PIN 5      // Relay pin

// Initialize Firebase
FirebaseData firebaseData;
FirebaseAuth auth;
FirebaseConfig config;

// Initialize Sensors
SoftwareSerial sds(SDS_RX, SDS_TX);
DHT dht(DHTPIN, DHTTYPE);

void setup() {
  Serial.begin(115200);
  sds.begin(9600);
  dht.begin();

  pinMode(ON_Board_LED, OUTPUT);
  digitalWrite(ON_Board_LED, HIGH);
  pinMode(RELAY_PIN, OUTPUT);
  digitalWrite(RELAY_PIN, LOW);

  // Connect to Wi-Fi
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  Serial.print("Connecting to Wi-Fi");
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("\nConnected to Wi-Fi!");

  // Configure Firebase
  config.database_url = DATABASE_URL;
  config.signer.tokens.legacy_token = DATABASE_SECRET;

  Firebase.begin(&config, &auth);
  Firebase.reconnectWiFi(true);
  Serial.println("Firebase Initialized");
}

void loop() {
  float pm25 = 0.0, pm10 = 0.0;
  float temperature = dht.readTemperature();
  float humidity = dht.readHumidity();

  // Check if DHT sensor reading is valid
  if (isnan(temperature) || isnan(humidity)) {
    Serial.println("Failed to read from DHT sensor!");
    return;
  }

  readSDS(&pm25, &pm10);

  Serial.println("========== Air Quality Data ==========");
  Serial.print("PM2.5: "); Serial.print(pm25); Serial.println(" µg/m³");
  Serial.print("PM10: "); Serial.print(pm10); Serial.println(" µg/m³");
  Serial.print("Temperature: "); Serial.print(temperature); Serial.println(" °C");
  Serial.print("Humidity: "); Serial.print(humidity); Serial.println(" %");

  // Upload data to Firebase
  if (Firebase.setFloat(firebaseData, "/AQI/PM2_5", pm25)) {
    Serial.println("PM2.5 updated successfully.");
  } else {
    Serial.print("Failed to update PM2.5: ");
    Serial.println(firebaseData.errorReason());
  }

  if (Firebase.setFloat(firebaseData, "/AQI/PM10", pm10)) {
    Serial.println("PM10 updated successfully.");
  } else {
    Serial.print("Failed to update PM10: ");
    Serial.println(firebaseData.errorReason());
  }

  if (Firebase.setFloat(firebaseData, "/AQI/Temperature", temperature)) {
    Serial.println("Temperature updated successfully.");
  } else {
    Serial.print("Failed to update Temperature: ");
    Serial.println(firebaseData.errorReason());
  }

  if (Firebase.setFloat(firebaseData, "/AQI/Humidity", humidity)) {
    Serial.println("Humidity updated successfully.");
  } else {
    Serial.print("Failed to update Humidity: ");
    Serial.println(firebaseData.errorReason());
  }

  // Relay control logic
  if (pm25 > 100 || pm10 > 150) {
    digitalWrite(RELAY_PIN, HIGH);
    Serial.println("WARNING: High pollution levels! Relay turned ON.");
    delay(15000); // Keep relay on for 15 seconds
    digitalWrite(RELAY_PIN, LOW);
    Serial.println("Relay turned OFF after 15 seconds.");
  } else {
    digitalWrite(RELAY_PIN, LOW);
    Serial.println("Air quality is normal. Relay turned OFF.");
  }

  delay(10000); // 5-second delay for real-time updates
}

void readSDS(float *pm25, float *pm10) {
  while (sds.available() && sds.read() != 0xAA) { } // Wait for start byte
  if (sds.available()) {
    byte buffer[10];
    buffer[0] = 0xAA;
    if (sds.available() >= 9) {
      sds.readBytes(&buffer[1], 9);
      if (buffer[9] == 0xAB) {
        int pm25int = (buffer[3] << 8) | buffer[2];
        int pm10int = (buffer[5] << 8) | buffer[4];
        *pm25 = pm25int / 10.0;
        *pm10 = pm10int / 10.0;
      }
    }
  }
}
