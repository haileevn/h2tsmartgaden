# Nghiệm thu firmware nhiều dòng — 2026-12-17

| Environment | Chip | Flash | Release | Binary ứng dụng |
|---|---|---|---|---|
| esp32-c3-super-mini | ESP32-C3 | 4MB | 8aa4a1f79ccd717d | 1.093.952 bytes |
| esp32-devkit-v1 | ESP32 | 4MB | 60a4eb680e2e026d | 1.078.080 bytes |
| esp32-s2-saola | ESP32-S2 | 4MB | bec860ba4e70ea1d | 1.007.632 bytes |
| esp32-s3-devkitc-n8 | ESP32-S3 | 8MB | 21e5a05e5aa58c29 | 1.028.224 bytes |

BUILD_VERIFIED: PlatformIO espressif32@6.10.0/Arduino framework, four images exported from actual upload settings, chip/header/layout/NVS/app bounds and checksum checked. No flash operation.

TEST_VERIFIED: 54 Pytest (real release packages for every board, permission guards, cross-board mismatch, all hardware prefixes); 40 Vitest (manifest/image SHA256, eFuse/security errors, flash-size and chip matching, protocol/UI regression); TypeScript and Ruff. Next.js production Docker build successful.

SIMULATION_VERIFIED: 13 Playwright on localhost, real API/private package downloads, switching all four profiles with correct GPIO guide, SVG download with every wire visible, responsive desktop/mobile, flash permission/grant/revoke and Wi-Fi setup regressions. USB chooser/device and local firmware portal radio/HTTP are mocked; no physical USB opened.

Screenshots: flash-multiboard-desktop.png, flash-multiboard-mobile.png. SVG illustrates functional connections, not physical header locations. Hardware component models remain unknown; no circuit ratings invented. No Internet deployment/DNS change/physical valve action.
