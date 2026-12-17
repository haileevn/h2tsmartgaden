#pragma once
#include "h2t_board.h"
// Generated from firmware/boards.json; this is a reference, not a physical pin position.
struct HardwareProfile {
 int soilAdc = H2T_SOIL_ADC;
 int valve = H2T_VALVE_PIN;
 int button = H2T_SETUP_PIN;
 bool activeHigh = true;
 int adcBits = 12;
 int adcMaximum = 4095;
};
