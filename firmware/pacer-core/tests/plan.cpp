// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later
//
// Runs a plan millisecond by millisecond and prints its ticks and changes of phase.
//     plan PLAN UNTIL_MS START_MS [BUTTON_PRESS_MS ...]
#include <cstdio>
#include <cstdlib>

#include "program.h"

int main(int argc, char** argv) {
  pacer::Program program;
  if (argc < 4 || !program.read(argv[1])) return 1;
  char text[pacer::Program::kTextSize];
  program.write(text, sizeof text);
  std::puts(text);
  const unsigned long until = std::strtoul(argv[2], nullptr, 10);
  const uint32_t start = static_cast<uint32_t>(std::strtoul(argv[3], nullptr, 10));
  program.start(start);
  int press = 4;
  for (unsigned long t = 0; t < until; ++t) {
    const uint32_t now = start + static_cast<uint32_t>(t);
    if (press < argc && t == std::strtoul(argv[press], nullptr, 10)) {
      program.next(now);
      ++press;
    }
    const pacer::Step step = program.update(now);
    if (step.changed) {
      if (const pacer::Phase* p = program.phase()) {
        std::printf("%lu phase %u %u %c\n", t, static_cast<unsigned>(program.index()), static_cast<unsigned>(p->target_spm),
                    static_cast<char>(p->mode));
      } else {
        std::printf("%lu end\n", t);
      }
    }
    if (step.tick) std::printf("%lu tick\n", t);
  }
  return 0;
}
