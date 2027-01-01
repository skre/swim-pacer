// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later
//
// Feeds a recording of the logger through the pacer, sample by sample, and prints what it does.
//     replay LOG.csv pool|openwater TARGET_SPM
#include <cstdio>
#include <cstdlib>
#include <cstring>

#include "pacer.h"

int main(int argc, char** argv) {
  if (argc != 4) {
    std::fprintf(stderr, "usage: replay LOG.csv pool|openwater TARGET_SPM\n");
    return 2;
  }
  std::FILE* f = std::fopen(argv[1], "r");
  if (!f) {
    std::perror(argv[1]);
    return 1;
  }
  pacer::Config config;
  config.open_water = std::strcmp(argv[2], "openwater") == 0;
  config.target_spm = std::strtof(argv[3], nullptr);
  pacer::Pacer p(config);

  char line[256];
  while (std::fgets(line, sizeof line, f)) {
    unsigned long t;
    float ax, ay, az, gx, gy, gz;
    if (std::sscanf(line, "%lu,%f,%f,%f,%f,%f,%f", &t, &ax, &ay, &az, &gx, &gy, &gz) != 7) continue;
    const pacer::Events e = p.update(static_cast<uint32_t>(t), gx, gy, gz);
    if (e.stroke) std::printf("stroke %lu %.2f\n", t, static_cast<double>(p.spm()));
    if (e.strokes_withdrawn) std::printf("withdraw %lu %u\n", t, static_cast<unsigned>(e.strokes_withdrawn));
    if (e.wall) std::printf("wall %lu %lu\n", t, static_cast<unsigned long>(p.pause_start_ms()));
    if (e.length) {
      std::printf("length %lu %lu %lu\n", t, static_cast<unsigned long>(p.last_length_strokes()),
                  static_cast<unsigned long>(p.last_length_ms()));
    }
    if (e.cue != pacer::Cue::None) {
      std::printf("cue %lu %.2f %s\n", t, static_cast<double>(p.spm()), e.cue == pacer::Cue::TooFast ? "fast" : "slow");
    }
  }
  std::fclose(f);
  std::printf("total %lu %lu\n", static_cast<unsigned long>(p.strokes()), static_cast<unsigned long>(p.lengths()));
  return 0;
}
