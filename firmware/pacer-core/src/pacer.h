// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later
//
// The pacer without any hardware: gyro samples in, strokes, lengths and cues out.
// Detection follows tools/plot_swim_log.py (change that first), but decides live, sample by sample.
#pragma once

#include <cstddef>
#include <cstdint>

namespace pacer {

struct Config {
  float sample_hz = 50.0f;
  bool open_water = false;  // bandpass instead of low-pass, no wall detection

  // Detection, as in plot_swim_log.py
  float stroke_hysteresis_dps = 20.0f;
  uint32_t refractory_ms = 450;
  float wall_dps = 15.0f;     // also: below this the roll axis is not followed
  float axis_memory_s = 15.0f;
  uint32_t wall_min_ms = 2000;
  uint32_t wall_pad_ms = 200;

  // Cues. One stroke is one full roll cycle (left and right arm). Starting values, not tested in water.
  float target_spm = 0.0f;  // 0: never cue
  float tolerance_spm = 2.0f;
  uint8_t strokes_off_target = 3;     // in a row on the same side, before the cue
  uint32_t cue_break_ms = 10000;      // silence after a cue
  uint32_t rate_timeout_ms = 4000;    // no stroke for so long: the rate is unknown
  uint8_t min_length_strokes = 4;     // fewer strokes before a rest are no length
};

enum class Cue : uint8_t { None, TooFast, TooSlow };

// What happened with one sample.
struct Events {
  bool stroke = false;
  bool wall = false;    // a rest at the wall was recognised; it began at pause_start_ms()
  bool length = false;  // that rest ended a length
  Cue cue = Cue::None;  // tell the swimmer
  uint8_t strokes_withdrawn = 0;  // strokes counted since the rest began, now known to be none
};

enum class State : uint8_t { Wall, Swimming, OnTarget, Overspeed, TooSlow };

class Pacer {
 public:
  explicit Pacer(const Config& config);

  Events update(uint32_t t_ms, float gx, float gy, float gz);

  // 0: no cues. The swimmer gets a few strokes to settle before the first cue.
  void set_target(float spm);

  State state() const;
  float spm() const { return spm_; }  // 0: not known
  uint32_t strokes() const { return strokes_; }
  uint32_t lengths() const { return lengths_; }
  // The axis the head turns about most, as a unit vector in the sensor's directions.
  const float* roll_axis() const { return axis_; }
  uint32_t pause_start_ms() const { return quiet_since_; }
  uint32_t last_length_strokes() const { return last_length_strokes_; }
  uint32_t last_length_ms() const { return last_length_ms_; }

 private:
  struct Biquad {
    float b0, b1, b2, a1, a2;
    float z1 = 0.0f, z2 = 0.0f;
    float step(float x);
  };
  static Biquad butterworth(bool high_pass, float fc_hz, float q, float sample_hz);

  static constexpr size_t kRecent = 8;  // more strokes than fit into a rest's first seconds
  void count_stroke(uint32_t t_ms, Events& out);
  void follow_axis(const float rate[3]);
  void update_wall(uint32_t t_ms, float gyro_norm, Events& out);
  void forget_rate();

  Config config_;
  bool started_ = false;
  float low_[3] = {};
  float norm_ = 0.0f;
  float roll_alpha_;
  float norm_alpha_;
  Biquad band_[3][4];

  float cov_[3][3] = {};
  float axis_[3] = {1.0f, 0.0f, 0.0f};
  bool axis_known_ = false;
  float axis_keep_;

  int lobe_ = 0;
  uint32_t recent_[kRecent] = {};  // times of the last strokes, newest first
  size_t recent_count_ = 0;
  uint32_t strokes_ = 0;
  size_t rate_strokes_ = 0;  // strokes in a row that the rate may use
  float spm_ = 0.0f;

  bool quiet_ = false;
  bool at_wall_ = false;
  bool left_wall_ = false;
  uint32_t quiet_since_ = 0;
  uint32_t quiet_last_ = 0;

  uint32_t length_start_ = 0;
  uint32_t length_strokes_ = 0;
  uint32_t lengths_ = 0;
  uint32_t last_length_strokes_ = 0;
  uint32_t last_length_ms_ = 0;

  int off_ = 0;  // strokes in a row over (positive) or under (negative) the target
  bool cued_ = false;
  uint32_t last_cue_ = 0;
};

}  // namespace pacer
