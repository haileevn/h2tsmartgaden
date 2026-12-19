#pragma once
#include <cstdint>
#include <initializer_list>
inline uint32_t fakeNow = 0;
inline uint32_t millis() { return fakeNow; }
