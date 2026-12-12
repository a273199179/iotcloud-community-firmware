#pragma once

namespace daikin {
#ifdef IOTCLOUD_DAIKIN_G1
constexpr int buttonPin = 19, co2LedPin = 5, vocPin = 34;
constexpr float defaultTemperatureOffset = 2.0f, defaultHumidityOffset = 1.0f;
constexpr const char *gasKey = "voc_level", *gasName = "VOC level", *gasNameZh = "VOC 等级", *gasUnit = "";
constexpr float gasThreshold = 1, gasMaximum = 4;
#else
constexpr int buttonPin = 34, co2LedPin = 4;
constexpr float defaultTemperatureOffset = 4.9f, defaultHumidityOffset = 0.0f;
constexpr const char *gasKey = "tvoc", *gasName = "TVOC", *gasNameZh = "总挥发性有机物", *gasUnit = "ppb";
constexpr float gasThreshold = 300, gasMaximum = 65535;
#endif
}
