// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later
//
// The phases of a swim: which target, how it is given, and for how long.
#pragma once

#include <cstddef>
#include <cstdint>

namespace pacer {

// The letters are those of the plan's text.
enum class Mode : char {
  Record = 'R',     // no signal
  Metronome = 'M',  // a tick for every arm stroke, two per roll cycle
  Deviation = 'D',  // a cue only when too fast or too slow
};

struct Phase {
  uint8_t target_spm;  // full roll cycles per minute
  Mode mode;
  uint32_t duration_s;  // 0: until the button is pressed
};

struct Step {
  bool tick = false;
  bool changed = false;  // another phase began, or the plan is over (phase() is null)
};

class Program {
 public:
  static constexpr size_t kMaxPhases = 12;
  static constexpr unsigned kTargetMin = 15;
  static constexpr unsigned kTargetMax = 60;
  static constexpr unsigned kDurationMax = 36000;
  static constexpr size_t kTextSize = kMaxPhases * 11 + 1;  // "60:M:36000;"

  // Phases as "26:M:300;32:D:0". On anything else returns false and keeps what it had.
  bool read(const char* text);
  void write(char* out, size_t size) const;

  size_t size() const { return size_; }
  void start(uint32_t t_ms);
  void next(uint32_t t_ms);  // the button
  void stop() { running_ = false; }
  Step update(uint32_t t_ms);

  size_t index() const { return index_; }
  const Phase* phase() const { return running_ ? &phases_[index_] : nullptr; }

 private:
  void enter(size_t index, uint32_t t_ms);

  Phase phases_[kMaxPhases] = {};
  size_t size_ = 0;
  size_t index_ = 0;
  bool running_ = false;
  bool changed_ = false;
  uint32_t since_ = 0;
  uint32_t ticks_ = 0;
};

}  // namespace pacer
