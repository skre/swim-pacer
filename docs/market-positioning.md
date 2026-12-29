# Market Positioning

## Existing Categories
1. **Open-Loop Underwater Metronomes** (e.g., FINIS Tempo Trainer Pro, Vimo Swim)
   - Fixed cadence beep; continues beeping during turns and pauses; no IMU-based stroke measurement.
2. **Smart Swim Goggles with HUD** (e.g., FORM)
   - Live visual metrics in the lens, but higher cost, goggle lock-in, and visual distraction during gliding/breathing.
3. **Smartwatches & Post-Workout Apps** (e.g., Swim.com, MySwimPro)
   - Strong post-swim analytics, but limited or no real-time closed-loop correction at the head.
4. **Underwater Cameras** (e.g., Action-Cams)
   - Best for occasional technique diagnostics (*Catch*, *High Elbow*), not for daily rhythm pacing.

## Differentiator (Closed-Loop)
- Measures actual head-roll stroke rate (`SPM`) via 6-axis IMU (`BMI270`).
- **Silent on target** — feedback only triggers on `OVERSPEED`.
- Automatic turn/pause detection and gyro offset auto-leveling.
- Open-source hardware, firmware, and Web Bluetooth companion app.
