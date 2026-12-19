#pragma once
#include "h2t_board.h"
// Generated from firmware/boards.json; this is a reference, not a physical pin position.
struct HardwareProfile {
 int soilAdc = H2T_SOIL_ADC;
 int valve = H2T_VALVE_PIN;
 int button = H2T_SETUP_PIN;
 int statusLed = H2T_STATUS_LED_PIN;
 int oledSda = H2T_OLED_SDA;
 int oledScl = H2T_OLED_SCL;
 bool activeHigh = true;
 int adcBits = 12;
 int adcMaximum = 4095;
};
