#include <ESP8266WiFi.h>
#include <SoftwareSerial.h>
#include <DHT.h>
#include <TimeLib.h>

#define ON_Board_LED 2  // Onboard LED, indicator when connecting to WiFi
#define SDS_RX 14        // RX pin for SDS011
#define SDS_TX 12        // TX pin for SDS011
#define DHTPIN 4         // Pin where the DHT sensor is connected
#define DHTTYPE DHT11    // DHT sensor type (DHT11/DHT22)
#define RELAY_PIN 5      // Pin where the relay is connected

SoftwareSerial sds(SDS_RX, SDS_TX);
DHT dht(DHTPIN, DHTTYPE);

const char* ssid = "goparajus";
const char* password = "Epsonw1972a";

void setup() {
  Serial.begin(115200);
  sds.begin(9600, SWSERIAL_8N1, SDS_RX, SDS_TX);
  dht.begin();
  
  pinMode(ON_Board_LED, OUTPUT);
  digitalWrite(ON_Board_LED, HIGH);
  pinMode(RELAY_PIN, OUTPUT);
  digitalWrite(RELAY_PIN, LOW);

  WiFi.begin(ssid, password);
  Serial.print("Connecting");
  while (WiFi.status() != WL_CONNECTED) {
    Serial.print(".");
    digitalWrite(ON_Board_LED, LOW);
    delay(200);
    digitalWrite(ON_Board_LED, HIGH);
    delay(200);
  }
  digitalWrite(ON_Board_LED, HIGH);
  Serial.println("\nConnected to WiFi");
}

void loop() {
  float pm25 = 0.0;
  float pm10 = 0.0;
  float temperature = dht.readTemperature();
  float humidity = dht.readHumidity();

  readSDS(&pm25, &pm10);

  Serial.println("========== Air Quality Data ==========");
  Serial.print("PM2.5: "); Serial.print(pm25); Serial.println(" µg/m³");
  Serial.print("PM10: "); Serial.print(pm10); Serial.println(" µg/m³");
  Serial.print("Temperature: "); Serial.print(temperature); Serial.println(" °C");
  Serial.print("Humidity: "); Serial.print(humidity); Serial.println(" %");

  if (pm25 > 100) {
    digitalWrite(RELAY_PIN, HIGH); // Turn ON relay if PM2.5 is high
    Serial.println("WARNING: High PM2.5 levels! Relay turned ON.");
  } else {
    digitalWrite(RELAY_PIN, LOW); // Turn OFF relay if PM2.5 is normal
    Serial.println("Air quality is normal. Relay turned OFF.");
  }

  delay(2 * 60 * 1000); // 2-minute delay
}

void readSDS(float *pm25, float *pm10) {
  while (sds.available() && sds.read() != 0xAA) { }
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
