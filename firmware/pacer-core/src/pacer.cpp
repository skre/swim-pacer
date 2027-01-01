// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later
#include "pacer.h"

#include <algorithm>
#include <cmath>
#include <cstdlib>

// Times are compared by their difference only, so the millisecond clock may overflow.

namespace pacer {
namespace {
constexpr float kPi = 3.14159265f;

float low_pass_alpha(float fc_hz, float sample_hz) {
  const float dt = 1.0f / sample_hz;
  return dt / (1.0f / (2.0f * kPi * fc_hz) + dt);
}
}  // namespace

float Pacer::Biquad::step(float x) {
  const float y = b0 * x + z1;
  z1 = b1 * x - a1 * y + z2;
  z2 = b2 * x - a2 * y;
  return y;
}

Pacer::Biquad Pacer::butterworth(bool high_pass, float fc_hz, float q, float sample_hz) {
  const float w = 2.0f * kPi * fc_hz / sample_hz;
  const float c = std::cos(w);
  const float alpha = std::sin(w) / (2.0f * q);
  const float a0 = 1.0f + alpha;
  const float edge = (high_pass ? 1.0f + c : 1.0f - c) / a0;
  Biquad b;
  b.b0 = edge / 2.0f;
  b.b1 = high_pass ? -edge : edge;
  b.b2 = edge / 2.0f;
  b.a1 = -2.0f * c / a0;
  b.a2 = (1.0f - alpha) / a0;
  return b;
}

Pacer::Pacer(const Config& config)
    : config_(config),
      roll_alpha_(low_pass_alpha(2.5f, config.sample_hz)),
      norm_alpha_(low_pass_alpha(1.5f, config.sample_hz)),
      axis_keep_(1.0f - 1.0f / (config.sample_hz * config.axis_memory_s)) {
  // Fourth-order Butterworth high-pass 0.4 Hz against swell, low-pass 2.5 Hz against splashes.
  for (auto& band : band_) {
    band[0] = butterworth(true, 0.4f, 0.5412f, config.sample_hz);
    band[1] = butterworth(true, 0.4f, 1.3066f, config.sample_hz);
    band[2] = butterworth(false, 2.5f, 0.5412f, config.sample_hz);
    band[3] = butterworth(false, 2.5f, 1.3066f, config.sample_hz);
  }
}

Events Pacer::update(uint32_t t_ms, float gx, float gy, float gz) {
  Events out;
  const float gyro[3] = {gx, gy, gz};
  const float norm = std::sqrt(gx * gx + gy * gy + gz * gz);
  if (!started_) {
    started_ = true;
    for (int i = 0; i < 3; ++i) low_[i] = gyro[i];
    norm_ = norm;
    length_start_ = t_ms;
  } else {
    for (int i = 0; i < 3; ++i) low_[i] += roll_alpha_ * (gyro[i] - low_[i]);
    norm_ += norm_alpha_ * (norm - norm_);
  }

  float rate[3];
  for (int i = 0; i < 3; ++i) {
    rate[i] = config_.open_water ? gyro[i] : low_[i];
    if (config_.open_water) {
      for (Biquad& b : band_[i]) rate[i] = b.step(rate[i]);
    }
  }
  if (norm_ >= config_.wall_dps) follow_axis(rate);
  const float roll = rate[0] * axis_[0] + rate[1] * axis_[1] + rate[2] * axis_[2];
  if (!config_.open_water) update_wall(t_ms, norm_, out);

  if (at_wall_ || (left_wall_ && t_ms - quiet_last_ <= config_.wall_pad_ms)) {
    lobe_ = 0;
    return out;
  }
  left_wall_ = false;

  if (rate_strokes_ > 0 && t_ms - recent_[0] > config_.rate_timeout_ms) forget_rate();

  if (roll > config_.stroke_hysteresis_dps) {
    if (lobe_ == -1 && (recent_count_ == 0 || t_ms - recent_[0] >= config_.refractory_ms)) count_stroke(t_ms, out);
    lobe_ = 1;
  } else if (roll < -config_.stroke_hysteresis_dps) {
    lobe_ = -1;
  }
  return out;
}

// Principal axis of the last seconds of movement; see roll_axes() in plot_swim_log.py.
void Pacer::follow_axis(const float rate[3]) {
  const float size = std::sqrt(rate[0] * rate[0] + rate[1] * rate[1] + rate[2] * rate[2]);
  if (size <= 0.0f) return;
  if (!axis_known_) {
    axis_known_ = true;
    for (int i = 0; i < 3; ++i) axis_[i] = rate[i] / size;
  }
  const float weight = 1.0f / std::max(size, 20.0f);
  float turned[3] = {};
  for (int i = 0; i < 3; ++i) {
    for (int k = 0; k < 3; ++k) {
      cov_[i][k] = axis_keep_ * cov_[i][k] + weight * rate[i] * rate[k];
      turned[i] += cov_[i][k] * axis_[k];
    }
  }
  const float length = std::sqrt(turned[0] * turned[0] + turned[1] * turned[1] + turned[2] * turned[2]);
  if (length <= 0.0f) return;
  for (int i = 0; i < 3; ++i) axis_[i] = turned[i] / length;
}

void Pacer::count_stroke(uint32_t t_ms, Events& out) {
  out.stroke = true;
  for (size_t i = kRecent - 1; i > 0; --i) recent_[i] = recent_[i - 1];
  recent_[0] = t_ms;
  if (recent_count_ < kRecent) ++recent_count_;
  ++strokes_;
  ++length_strokes_;
  if (rate_strokes_ < kRecent) ++rate_strokes_;

  // Median of the last three intervals: one missed or doubled stroke does not move it.
  if (rate_strokes_ < 4) return;
  const uint32_t a = recent_[0] - recent_[1];
  const uint32_t b = recent_[1] - recent_[2];
  const uint32_t c = recent_[2] - recent_[3];
  const uint32_t median = std::max(std::min(a, b), std::min(std::max(a, b), c));
  spm_ = 60000.0f / static_cast<float>(median);

  const State now = state();
  if (now == State::Overspeed) {
    off_ = off_ > 0 ? std::min(off_ + 1, 255) : 1;
  } else if (now == State::TooSlow) {
    off_ = off_ < 0 ? std::max(off_ - 1, -255) : -1;
  } else {
    off_ = 0;
  }
  if (std::abs(off_) >= config_.strokes_off_target && (!cued_ || t_ms - last_cue_ >= config_.cue_break_ms)) {
    out.cue = off_ > 0 ? Cue::TooFast : Cue::TooSlow;
    cued_ = true;
    last_cue_ = t_ms;
  }
}

void Pacer::update_wall(uint32_t t_ms, float gyro_norm, Events& out) {
  if (gyro_norm >= config_.wall_dps) {
    if (at_wall_) {
      at_wall_ = false;
      left_wall_ = true;
      length_start_ = quiet_last_;
    }
    quiet_ = false;
    return;
  }
  if (!quiet_) {
    quiet_ = true;
    quiet_since_ = t_ms;
  }
  quiet_last_ = t_ms;
  if (at_wall_ || t_ms - quiet_since_ < config_.wall_min_ms) return;

  // The rest began wall_min_ms ago: strokes counted since then were none.
  at_wall_ = true;
  out.wall = true;
  while (recent_count_ > 0 && length_strokes_ > 0 &&
         t_ms - recent_[0] <= t_ms - quiet_since_ + config_.wall_pad_ms) {
    for (size_t i = 1; i < kRecent; ++i) recent_[i - 1] = recent_[i];
    --recent_count_;
    --strokes_;
    --length_strokes_;
    ++out.strokes_withdrawn;
  }
  if (length_strokes_ >= config_.min_length_strokes) {
    out.length = true;
    ++lengths_;
    last_length_strokes_ = length_strokes_;
    last_length_ms_ = quiet_since_ - length_start_;
  }
  length_strokes_ = 0;
  forget_rate();
}

void Pacer::forget_rate() {
  rate_strokes_ = 0;
  spm_ = 0.0f;
  off_ = 0;
}

void Pacer::set_target(float spm) {
  config_.target_spm = spm;
  off_ = 0;
}

State Pacer::state() const {
  if (at_wall_ || strokes_ == 0) return State::Wall;
  if (spm_ <= 0.0f || config_.target_spm <= 0.0f) return State::Swimming;
  if (spm_ > config_.target_spm + config_.tolerance_spm) return State::Overspeed;
  return spm_ < config_.target_spm - config_.tolerance_spm ? State::TooSlow : State::OnTarget;
}

}  // namespace pacer
