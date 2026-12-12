#pragma once
#include <math.h>
#include <stdint.h>

namespace daikin {
// G1 TGS2602. Factory response tables (0x3f40a300, 0x3f40a494) scaled
// by 10000. See DAIKIN/README.md for the reference and measurement units.
inline float g1GasCorrection(float temperature, float humidity) {
  static constexpr uint16_t response[] = {
    26683,26683,19751,16564,14620,13270,12261,11467,10822,10282,
    9823,9425,9075,8766,8488,8238,8010,7802,7611,7435,
    7271,7119,6976,6843,6718,6600,6488,6383,6283,6188,
    6098,6012,5929,5851,5775,5703,5634,5567,5503,5441,
    5382,5325,5269,5216,5164,5114,5065,5018,4973,4928,
    4885,4843,4803,4763,4725,4687,4651,4615,4580,4547,
    4514,4481,4450,4419,4389,4359,4331,4302,4275,4248,
    4221,4196,4170,4145,4121,4097,4073,4050,4028,4006,
    3984,3962,3941,3921,3900,3880,3861,3841,3822,3804,
    3785,3767,3749,3732,3714,3697,3681,3664,3648,3632,3616
  };
  static constexpr float pressure[] = {1,1.2589f,1.5849f,1.9953f,2.5119f,3.1623f,
    3.9811f,5.0119f,6.3096f,7.9433f,10,12.589f,15.849f,19.953f,25.119f,31.628f};
  const float index = fminf(14.99f, fmaxf(0, 75 * temperature / (temperature + 237.3f)));
  const unsigned i = unsigned(index);
  const float vapor = (pressure[i] + (pressure[i+1] - pressure[i]) * (index-i)) * 0.0611f * humidity;
  const float ratio = 622 * vapor / (1013.25f - vapor);
  const float position = fminf(99.9f, ratio * (1.3247f + 0.0021f * ratio));
  const unsigned j = unsigned(position);
  return (response[j] + (response[j+1] - response[j]) * (position-j)) / 10000.0f;
}

struct G1Voc {
  float filtered = 0, baseline = 0, peak = 0;
  uint32_t started = 0, window = 0, changed = 0;
  unsigned stage = 0;

  unsigned warmupSeconds(uint32_t now) const {
    const uint32_t elapsed = now - started;
    if (baseline || !filtered || elapsed >= 300000) return 0;
    return (300000 - elapsed + 999) / 1000;
  }

  // Called every three seconds with a fresh, compensated climate sample.
  // A falling sensor resistance means worsening air. Recovery is rate limited.
  unsigned sample(uint32_t mv, float temperature, float humidity, uint32_t now) {
    if (!mv || mv >= 3178 || !isfinite(temperature) || !isfinite(humidity) ||
        temperature < -42 || temperature > 125 || humidity < 0 || humidity > 100) return 0;
    if (!filtered) started = now;
    const float resistance = 34000000.0f / mv - 10700;
    filtered += (resistance - filtered) * 0.15351802f;
    if (warmupSeconds(now)) return 0;
    const float current = truncf(truncf(filtered) / g1GasCorrection(temperature, humidity));
    if (current <= 0) return 0;
    if (!baseline || uint32_t(now - window) >= 1200000) {
      if (!stage) baseline = fmaxf(current, peak);
      window = now;
      peak = 0;
    }
    peak = fmaxf(current, peak);
    if (!stage) baseline = fmaxf(baseline, current);
    const float relative = current / baseline;
    static constexpr float rising[] = {0.94f,0.89f,0.84f,0.78f};
    static constexpr float falling[] = {0.97f,0.92f,0.86f,0.82f};
    unsigned target = 0;
    while (target < 4 && relative < rising[target]) ++target;
    if (target > stage) {
      stage = target;
      changed = now;
    } else if (stage && relative >= falling[stage-1] && uint32_t(now - changed) >= 45000) {
      changed = now;
      if (--stage == 0) {
        baseline = peak = current;
        window = now;
      }
    }
    return stage == 0 ? 1 : stage <= 2 ? 2 : 4;
  }
};
}
