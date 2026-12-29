// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later

#include <LittleFS.h>
#include <M5Unified.h>
#include <WiFi.h>
#include <esp_bt.h>

namespace {
constexpr uint32_t SAMPLE_HZ = 50;
constexpr uint32_t SAMPLE_PERIOD_US = 1000000UL / SAMPLE_HZ;
constexpr size_t FLUSH_EVERY_N_SAMPLES = 50;
constexpr uint32_t MIN_FREE_BYTES = 128 * 1024;
constexpr uint32_t STOP_HOLD_MS = 2000;

const char* const SESSION_TAGS[] = {"25m", "50m", "ow"};
constexpr size_t NUM_TAGS = sizeof(SESSION_TAGS) / sizeof(SESSION_TAGS[0]);
size_t selected_tag_idx = 0;

bool fs_ready = false;
bool recording = false;
bool stop_armed = false;
uint32_t btn_a_down_ms = 0;
uint32_t session_id = 0;
uint32_t sample_count = 0;
size_t free_at_start = 0;
size_t bytes_written = 0;
uint32_t record_start_ms = 0;
uint32_t last_sample_us = 0;

File log_file;
char current_path[48] = {0};

void disable_radios() {
  WiFi.disconnect(true);
  WiFi.mode(WIFI_OFF);
  btStop();
  esp_bt_controller_disable();
}

uint32_t find_next_session_id() {
  uint32_t max_id = 0;
  File root = LittleFS.open("/");
  if (!root || !root.isDirectory()) return 1;

  File entry = root.openNextFile();
  while (entry) {
    const char* name = entry.name();
    unsigned long id = 0;
    if (sscanf(name, "/swim_%lu", &id) == 1 || sscanf(name, "swim_%lu", &id) == 1) {
      if (id > max_id) max_id = static_cast<uint32_t>(id);
    }
    entry = root.openNextFile();
  }
  return max_id + 1;
}

size_t free_fs_bytes() {
  size_t total = LittleFS.totalBytes();
  size_t used = LittleFS.usedBytes();
  return (total > used) ? (total - used) : 0;
}

bool start_recording() {
  if (!fs_ready || recording) return false;
  // LittleFS.usedBytes() walks the whole filesystem (tens of ms once logs exist),
  // so free space is read once here and tracked by bytes written while recording.
  free_at_start = free_fs_bytes();
  if (free_at_start < MIN_FREE_BYTES) {
    M5.Display.fillScreen(TFT_BLACK);
    M5.Display.setCursor(4, 12);
    M5.Display.println("FLASH FULL");
    delay(1500);
    return false;
  }

  session_id = find_next_session_id();
  const char* tag = SESSION_TAGS[selected_tag_idx];
  snprintf(current_path, sizeof(current_path), "/swim_%03lu_%s.csv",
           static_cast<unsigned long>(session_id), tag);

  log_file = LittleFS.open(current_path, FILE_WRITE);
  if (!log_file) return false;

  log_file.printf("# tag=%s\n", tag);
  log_file.println("t_ms,ax,ay,az,gx,gy,gz,temp_c");
  sample_count = 0;
  bytes_written = 0;
  record_start_ms = millis();
  last_sample_us = micros();
  stop_armed = false;
  recording = true;
  return true;
}

void stop_recording() {
  if (!recording) return;
  recording = false;
  stop_armed = false;
  if (log_file) {
    log_file.flush();
    log_file.close();
  }
}

// Drawn only on state changes: a periodic full redraw flickers and delays samples.
void draw_ui() {
  auto& lcd = M5.Display;
  lcd.startWrite();
  lcd.fillScreen(TFT_BLACK);
  lcd.setTextSize(1);
  lcd.setTextColor(TFT_WHITE, TFT_BLACK);

  lcd.setCursor(4, 4);
  if (!fs_ready) {
    lcd.setTextColor(TFT_RED, TFT_BLACK);
    lcd.println("FS ERROR");
  } else if (recording) {
    lcd.setTextColor(TFT_GREEN, TFT_BLACK);
    lcd.printf("REC #%03lu [%s]\n",
               static_cast<unsigned long>(session_id),
               SESSION_TAGS[selected_tag_idx]);
    lcd.setTextColor(TFT_DARKGREY, TFT_BLACK);
    lcd.println("Hold BtnA 2s to stop");
  } else {
    lcd.setTextColor(TFT_CYAN, TFT_BLACK);
    lcd.printf("READY  TAG:[%s]\n", SESSION_TAGS[selected_tag_idx]);
    lcd.setTextColor(TFT_WHITE, TFT_BLACK);
    lcd.println("BtnA:Start BtnB:Tag");
    lcd.printf("Free: %u KB\n", static_cast<unsigned int>(free_fs_bytes() / 1024));
    if (current_path[0] != '\0') {
      lcd.printf("Last: %s\n", current_path);
    }
    lcd.printf("Bat: %d%%\n", M5.Power.getBatteryLevel());
  }
  lcd.endWrite();
}

void dump_all_files() {
  if (recording) {
    Serial.println("ERR: Stop recording first.");
    return;
  }
  File root = LittleFS.open("/");
  if (!root || !root.isDirectory()) {
    Serial.println("ERR: Cannot open root.");
    return;
  }
  File entry = root.openNextFile();
  while (entry) {
    if (!entry.isDirectory()) {
      Serial.printf("--- FILE %s (%u bytes) ---\n", entry.name(), static_cast<unsigned int>(entry.size()));
      while (entry.available()) {
        Serial.write(entry.read());
      }
      Serial.printf("\n--- END %s ---\n", entry.name());
    }
    entry = root.openNextFile();
  }
}

void clear_all_files() {
  if (recording) {
    Serial.println("ERR: Stop recording first.");
    return;
  }
  File root = LittleFS.open("/");
  if (!root || !root.isDirectory()) return;
  File entry = root.openNextFile();
  while (entry) {
    String path = String("/") + entry.name();
    entry.close();
    LittleFS.remove(path);
    entry = root.openNextFile();
  }
  current_path[0] = '\0';
  Serial.println("OK: LittleFS cleared.");
}

void handle_serial_commands() {
  if (!Serial.available()) return;
  String cmd = Serial.readStringUntil('\n');
  cmd.trim();
  cmd.toUpperCase();

  if (cmd == "LS") {
    File root = LittleFS.open("/");
    File entry = root.openNextFile();
    while (entry) {
      Serial.printf("%s\t%u bytes\n", entry.name(), static_cast<unsigned int>(entry.size()));
      entry = root.openNextFile();
    }
  } else if (cmd == "DUMP") {
    dump_all_files();
  } else if (cmd == "CLEAR") {
    clear_all_files();
  }
}
}  // namespace

void setup() {
  auto cfg = M5.config();
  M5.begin(cfg);
  disable_radios();

  Serial.begin(115200);
  delay(300);

  fs_ready = LittleFS.begin(true);
  if (fs_ready) {
    session_id = find_next_session_id() - 1;
  }


  M5.Display.setRotation(1);
  draw_ui();
}

void loop() {
  M5.update();
  handle_serial_commands();

  if (!recording) {
    if (M5.BtnB.wasPressed()) {
      selected_tag_idx = (selected_tag_idx + 1) % NUM_TAGS;
      draw_ui();
    }
    if (M5.BtnA.wasPressed()) {
      start_recording();
      draw_ui();
    }
  } else {
    if (M5.BtnA.wasPressed()) {
      stop_armed = true;
      btn_a_down_ms = millis();
    }
    if (stop_armed) {
      if (M5.BtnA.isPressed()) {
        if ((millis() - btn_a_down_ms) >= STOP_HOLD_MS) {
          stop_recording();
          draw_ui();
        }
      } else {
        stop_armed = false;
      }
    }
  }

  if (recording) {
    const uint32_t now_us = micros();
    if (static_cast<uint32_t>(now_us - last_sample_us) >= SAMPLE_PERIOD_US) {
      last_sample_us += SAMPLE_PERIOD_US;

      float ax = 0.0f, ay = 0.0f, az = 0.0f;
      float gx = 0.0f, gy = 0.0f, gz = 0.0f;
      float temp_c = NAN;

      M5.Imu.getAccel(&ax, &ay, &az);
      M5.Imu.getGyro(&gx, &gy, &gz);
      M5.Imu.getTemp(&temp_c);

      const uint32_t t_ms = millis() - record_start_ms;
      bytes_written += log_file.printf("%lu,%.4f,%.4f,%.4f,%.3f,%.3f,%.3f,%.2f\n",
                      static_cast<unsigned long>(t_ms),
                      ax, ay, az, gx, gy, gz, temp_c);

      sample_count++;
      if ((sample_count % FLUSH_EVERY_N_SAMPLES) == 0) {
        log_file.flush();
      }
      if (bytes_written + (MIN_FREE_BYTES / 2) > free_at_start) {
        stop_recording();
        draw_ui();
      }
    }
  }
}
