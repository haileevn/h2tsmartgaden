#include <cassert>
#include <cmath>
#include <cstdio>
#include "../shared/soil_sensor.h"

int main(){
 h2t::SoilCalibration normal{3000,1200},inverted{1000,3000};
 assert(normal.valid()&&inverted.valid());
 assert(normal.percent(3000)==0&&normal.percent(1200)==100&&normal.percent(2100)==50);
 assert(inverted.percent(2000)==50);
 assert(normal.percent(3500)==0&&normal.percent(500)==100);
 assert(!h2t::SoilCalibration({1000,1050}).valid());
 assert(!h2t::SoilCalibration({0,2000}).valid());
 assert(!h2t::SoilCalibration({4095,2000}).valid());
 assert(!h2t::SoilCalibration({1000,1000}).valid());
 assert(std::isnan(normal.percent(0))&&std::isnan(normal.percent(4095)));
 assert(!normal.rawValid(-1)&&!normal.rawValid(4095)&&normal.rawValid(2100));
 std::puts("Soil sensor calibration/range/inverted/clamping guards passed");
}
