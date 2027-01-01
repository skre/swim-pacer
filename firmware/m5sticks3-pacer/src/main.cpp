// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later

// Pacer test on the M5StickS3: ticks the stroke rate or gives a cue when it is off target, alone or
// in the phases of a plan, and always records the raw data in the same format as m5sticks3-log.
#include <LittleFS.h>
#include <M5Unified.h>
#include <Preferences.h>
#include <WiFi.h>
#include <esp_bt.h>
#include <pacer.h>
#include <program.h>

namespace {
constexpr uint32_t SAMPLE_HZ = 50;
constexpr uint32_t SAMPLE_PERIOD_US = 1000000UL / SAMPLE_HZ;
constexpr size_t FLUSH_EVERY_N_SAMPLES = 50;
constexpr uint32_t MIN_FREE_BYTES = 128 * 1024;
constexpr uint32_t STOP_HOLD_MS = 2000;
constexpr uint32_t HOLD_MS = 800;
constexpr int TARGET_MIN = pacer::Program::kTargetMin;  // full roll cycles (left and right arm) per minute
constexpr int TARGET_MAX = pacer::Program::kTargetMax;
constexpr uint32_t CUE_MS = 600;
constexpr float TOO_FAST_HZ = 2500.0f;
constexpr float TOO_SLOW_HZ = 1250.0f;
constexpr float TICK_HZ = 3200.0f;
constexpr uint32_t TICK_MS = 50;

const char* const SESSION_TAGS[] = {"25m", "50m", "ow"};
constexpr size_t NUM_TAGS = sizeof(SESSION_TAGS) / sizeof(SESSION_TAGS[0]);
size_t selected_tag_idx = 0;
int target_spm = 30;

enum class Pacing : uint8_t { Off, Deviation, Metronome, Plan };
const char* const PACING_NAMES[] = {"off (log only)", "cue if off", "metronome", "plan"};
Pacing pacing = Pacing::Off;
pacer::Program plan;     // as sent by the web app; empty: none
pacer::Program program;  // what runs while recording

Preferences settings;
pacer::Pacer brain{pacer::Config()};
bool cue_on = false;
uint32_t cue_start_ms = 0;

bool fs_ready = false;
bool recording = false;
bool log_full = false;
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

void load_program() {
  program = pacer::Program();
  if (pacing == Pacing::Off) return;
  if (pacing == Pacing::Plan) {
    program = plan;
  } else {
    char text[16];
    snprintf(text, sizeof text, "%d:%c:0", target_spm, pacing == Pacing::Metronome ? 'M' : 'D');
    program.read(text);
  }
  program.start(0);  // in the recording's own time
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

  pacer::Config config;
  config.sample_hz = static_cast<float>(SAMPLE_HZ);
  config.open_water = strcmp(tag, "ow") == 0;
  brain = pacer::Pacer(config);
  load_program();
  cue_on = false;
  log_full = false;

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

void close_log() {
  if (!log_file) return;
  log_file.flush();
  log_file.close();
}

void stop_recording() {
  if (!recording) return;
  recording = false;
  stop_armed = false;
  cue_on = false;
  program.stop();
  if (log_file) {
    const float* a = brain.roll_axis();
    log_file.printf("# roll_axis=%.2f,%.2f,%.2f\n", a[0], a[1], a[2]);
  }
  close_log();
}

// Drawn only on state changes: a periodic full redraw flickers and delays samples.
void draw_ui() {
  auto& lcd = M5.Display;
  lcd.startWrite();
  if (cue_on) {
    lcd.fillScreen(TFT_WHITE);
    lcd.endWrite();
    return;
  }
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
    if (const pacer::Phase* p = program.phase()) {
      lcd.setTextColor(TFT_WHITE, TFT_BLACK);
      lcd.printf("%u/%u: %u/min %s\n", static_cast<unsigned>(program.index() + 1), static_cast<unsigned>(program.size()),
                 static_cast<unsigned>(p->target_spm),
                 p->mode == pacer::Mode::Metronome ? "tick" : p->mode == pacer::Mode::Deviation ? "cue" : "silent");
    }
    lcd.setTextColor(TFT_DARKGREY, TFT_BLACK);
    lcd.println("Hold BtnA 2s to stop");
    if (pacing == Pacing::Plan) lcd.println("B: next phase");
    if (log_full) {
      lcd.setTextColor(TFT_RED, TFT_BLACK);
      lcd.println("FLASH FULL, NO LOG");
    }
  } else {
    lcd.setTextColor(TFT_CYAN, TFT_BLACK);
    lcd.printf("READY  TAG:[%s]\n", SESSION_TAGS[selected_tag_idx]);
    lcd.setTextColor(TFT_WHITE, TFT_BLACK);
    lcd.printf("Pace: %s\n", PACING_NAMES[static_cast<size_t>(pacing)]);
    if (pacing == Pacing::Plan) {
      lcd.printf("Phases: %u\n", static_cast<unsigned>(plan.size()));
    } else if (pacing != Pacing::Off) {
      lcd.printf("Target: %d/min\n", target_spm);
    }
    lcd.println("A:Start B:Target");
    lcd.println("Hold A:Pace B:Tag");
    lcd.printf("Free: %u KB\n", static_cast<unsigned int>(free_fs_bytes() / 1024));
    if (current_path[0] != '\0') {
      lcd.printf("Last: %s\n", current_path);
    }
    lcd.printf("Bat: %d%%\n", M5.Power.getBatteryLevel());
  }
  lcd.endWrite();
}

void start_cue(float tone_hz) {
  cue_on = true;
  cue_start_ms = millis();
  M5.Speaker.tone(tone_hz, CUE_MS);  // plays in the background
  draw_ui();
}

void end_cue() {
  cue_on = false;
  draw_ui();
}

void log_line(const char* text) {
  if (log_file) bytes_written += log_file.println(text);
}

void begin_phase(uint32_t t_ms) {
  const pacer::Phase* p = program.phase();
  brain.set_target(p && p->mode == pacer::Mode::Deviation ? p->target_spm : 0.0f);
  char line[64];
  snprintf(line, sizeof line, "# phase t_ms=%lu target_spm=%u mode=%c", static_cast<unsigned long>(t_ms),
           p ? static_cast<unsigned>(p->target_spm) : 0u, p ? static_cast<char>(p->mode) : 'R');
  log_line(line);
  if (!p || program.index() > 0) {  // the first phase has the cue of the start
    // Two notes: rising for the next phase, falling for the end of the plan. The second waits for the first.
    M5.Speaker.tone(p ? 1600.0f : 2600.0f, 250, 0, true);
    M5.Speaker.tone(p ? 2600.0f : 1600.0f, 350, 0, false);
  }
  draw_ui();
}

void next_target() {
  if (++target_spm > TARGET_MAX) target_spm = TARGET_MIN;
  settings.putInt("target", target_spm);
}

void set_pacing(Pacing to) {
  pacing = to;
  settings.putUChar("pacing", static_cast<uint8_t>(pacing));
}

void next_pacing() {
  const Pacing last = plan.size() ? Pacing::Plan : Pacing::Metronome;
  set_pacing(pacing >= last ? Pacing::Off : static_cast<Pacing>(static_cast<uint8_t>(pacing) + 1));
}

// "PLAN" shows the plan, "PLAN 26:M:300;32:D:0" sets and "PLAN OFF" removes it. Each answers "PLAN ..." or "ERR: ...".
void handle_plan(const String& text) {
  if (recording) {
    Serial.println("ERR: Stop recording first.");
    return;
  }
  if (text == "OFF") {
    plan = pacer::Program();
    settings.remove("plan");
    if (pacing == Pacing::Plan) set_pacing(Pacing::Off);
  } else if (text.length()) {
    if (!plan.read(text.c_str())) {
      Serial.println("ERR: Bad plan.");
      return;
    }
    settings.putString("plan", text);
    set_pacing(Pacing::Plan);
  }
  char now[pacer::Program::kTextSize];
  plan.write(now, sizeof now);
  Serial.printf("PLAN %s\n", plan.size() ? now : "OFF");
  draw_ui();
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
  } else if (cmd == "PLAN" || cmd.startsWith("PLAN ")) {
    String text = cmd.substring(4);
    text.trim();
    handle_plan(text);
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

  settings.begin("pacer");
  target_spm = settings.getInt("target", 30);
  if (target_spm < TARGET_MIN || target_spm > TARGET_MAX) target_spm = 30;
  if (settings.isKey("plan")) plan.read(settings.getString("plan").c_str());
  const uint8_t saved = settings.getUChar("pacing", 0);
  if (saved <= static_cast<uint8_t>(plan.size() ? Pacing::Plan : Pacing::Metronome)) pacing = static_cast<Pacing>(saved);

  M5.BtnA.setHoldThresh(HOLD_MS);
  M5.BtnB.setHoldThresh(HOLD_MS);
  M5.Speaker.setVolume(255);
  M5.Display.setRotation(1);
  draw_ui();
}

void loop() {
  M5.update();
  handle_serial_commands();

  if (!recording) {
    if (M5.BtnB.wasHold()) {
      selected_tag_idx = (selected_tag_idx + 1) % NUM_TAGS;
      draw_ui();
    } else if (M5.BtnB.wasClicked()) {
      next_target();
      draw_ui();
    }
    if (M5.BtnA.wasHold()) {
      next_pacing();
      draw_ui();
    } else if (M5.BtnA.wasClicked()) {
      // The cue at the start shows that sound and light work.
      if (start_recording()) {
        start_cue(TOO_FAST_HZ);
      } else {
        draw_ui();
      }
    }
  } else {
    if (cue_on && millis() - cue_start_ms >= CUE_MS) end_cue();
    if (pacing == Pacing::Plan && M5.BtnB.wasClicked()) program.next(millis() - record_start_ms);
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
    const uint32_t t_plan = millis() - record_start_ms;
    const pacer::Step step = program.update(t_plan);
    if (step.changed) begin_phase(t_plan);
    if (step.tick) M5.Speaker.tone(TICK_HZ, TICK_MS, 1);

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
      if (log_file) {
        bytes_written += log_file.printf("%lu,%.4f,%.4f,%.4f,%.3f,%.3f,%.3f,%.2f\n",
                                         static_cast<unsigned long>(t_ms),
                                         ax, ay, az, gx, gy, gz, temp_c);
        sample_count++;
        if ((sample_count % FLUSH_EVERY_N_SAMPLES) == 0) {
          log_file.flush();
        }
      }
      const pacer::Cue cue = brain.update(t_ms, gx, gy, gz).cue;
      if (cue != pacer::Cue::None) {
        const bool fast = cue == pacer::Cue::TooFast;
        char line[48];
        snprintf(line, sizeof line, "# cue t_ms=%lu kind=%s", static_cast<unsigned long>(t_ms), fast ? "fast" : "slow");
        log_line(line);
        start_cue(fast ? TOO_FAST_HZ : TOO_SLOW_HZ);
      }
      // A full flash ends the recording, not the pacing.
      if (log_file && bytes_written + (MIN_FREE_BYTES / 2) > free_at_start) {
        close_log();
        log_full = true;
        draw_ui();
      }
    }
  }
}
