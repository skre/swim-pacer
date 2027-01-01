// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later
#include "program.h"

#include <cstdio>

namespace pacer {
namespace {
// Digits only, and no larger than max; moves the text on.
bool read_number(const char*& s, uint32_t max, uint32_t& out) {
  if (*s < '0' || *s > '9') return false;
  out = 0;
  for (; *s >= '0' && *s <= '9'; ++s) {
    out = out * 10 + static_cast<uint32_t>(*s - '0');
    if (out > max) return false;
  }
  return true;
}
}  // namespace

bool Program::read(const char* text) {
  Phase phases[kMaxPhases] = {};
  size_t n = 0;
  for (const char* s = text;; ++s) {
    if (n == kMaxPhases) return false;
    uint32_t target = 0;
    if (!read_number(s, kTargetMax, target) || target < kTargetMin || *s++ != ':') return false;
    const char mode = *s;
    if (mode != 'R' && mode != 'M' && mode != 'D') return false;
    if (*++s != ':') return false;
    ++s;
    uint32_t duration = 0;
    if (!read_number(s, kDurationMax, duration)) return false;
    phases[n].target_spm = static_cast<uint8_t>(target);
    phases[n].mode = static_cast<Mode>(mode);
    phases[n].duration_s = duration;
    ++n;
    if (*s == '\0') break;
    if (*s != ';') return false;
  }
  for (size_t i = 0; i < n; ++i) phases_[i] = phases[i];
  size_ = n;
  running_ = false;
  return true;
}

void Program::write(char* out, size_t size) const {
  if (size == 0) return;
  out[0] = '\0';
  size_t used = 0;
  for (size_t i = 0; i < size_ && used < size; ++i) {
    const Phase& p = phases_[i];
    used += static_cast<size_t>(std::snprintf(out + used, size - used, "%s%u:%c:%lu", i ? ";" : "", static_cast<unsigned>(p.target_spm),
                                              static_cast<char>(p.mode), static_cast<unsigned long>(p.duration_s)));
  }
}

void Program::enter(size_t index, uint32_t t_ms) {
  index_ = index;
  running_ = index < size_;
  changed_ = true;
  since_ = t_ms;
  ticks_ = 0;
}

void Program::start(uint32_t t_ms) { enter(0, t_ms); }

void Program::next(uint32_t t_ms) {
  if (running_) enter(index_ + 1, t_ms);
}

Step Program::update(uint32_t t_ms) {
  Step out;
  if (running_ && phases_[index_].duration_s > 0) {
    const uint32_t length = phases_[index_].duration_s * 1000;
    if (t_ms - since_ >= length) enter(index_ + 1, since_ + length);  // a late call does not add up
  }
  out.changed = changed_;
  changed_ = false;
  if (!running_ || phases_[index_].mode != Mode::Metronome) return out;
  // Counted from the start of the phase, so rounding does not add up. After a hitch ticks are left out.
  const uint64_t due = static_cast<uint64_t>(t_ms - since_) * phases_[index_].target_spm / 30000;
  if (due >= ticks_) {
    out.tick = true;
    ticks_ = static_cast<uint32_t>(due) + 1;
  }
  return out;
}

}  // namespace pacer
