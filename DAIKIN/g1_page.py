"""Specialize the pinned shared Daikin page for the analog G1 sensor."""
import re


def g1_page(page):
    # The shared bundle uses pipe-delimited translation columns. Replace the
    # complete messages without changing their positions or adding UI scripts.
    text = page.decode()
    messages = {
        'Default: subtract 4.9 °C.': 'Default correction is −2 °C and +1 %RH. Positive temperature offsets reduce the reading.',
        '默认温度减 4.9°C': '默认温度减 2°C，湿度加 1 %RH。温度填正数降低读数，负数提高读数。',
        'Restore temperature subtraction to': 'Restore the default correction of −2 °C and +1 %RH?',
        '将温度减去值恢复为': '恢复温度减 2°C、湿度加 1 %RH？',
        'Choose PM2.5 or PM10 for the PM lamp': 'Select PM2.5 or PM10 for the PM lamp. The VOC lamp uses levels 1, 2 and 4.',
        'PM 灯选择 PM2.5 或 PM10': 'PM 灯可选 PM2.5 或 PM10，VOC 灯按等级 1、2、4 判定。',
        'Reference ≤300 ppb': 'Level 1 / 2 / 4 · 5 min warmup',
        '建议参考 ≤300 ppb': '等级 1 / 2 / 4 · 预热 5 分钟',
    }
    for prefix, message in messages.items():
        text, count = re.subn(r'(?<=\|)' + re.escape(prefix) + r'[^|]*', message, text)
        if count != 1:
            raise ValueError('Shared G1 page message changed: ' + prefix)
    # Fail the build if the locked frontend no longer exposes a matching field.
    replacements = {
        '["tvoc","ppb",65535]': '["voc_level","1–4",4]',
        '["tvoc","ppb"]': '["voc_level",""]',
        '["tvoc",300]': '["voc_level",1]',
        'tvoc:{unit:"ppb",max:1e3,bands:[[300,"reference","ok"],[1/0,"ventilate","warn"]]}':
            'voc_level:{unit:"",max:4,bands:[[1,"reference","ok"],[2,"ventilate","warn"],[1/0,"ventilate","bad"]]}',
        'temperature_offset:4.9,humidity_offset:0': 'temperature_offset:2,humidity_offset:1',
        'value:4.9': 'value:2',
        'tvoc_warmup_seconds_remaining': 'voc_warmup_seconds_remaining',
        ',["formaldehyde","mg/m³",5]': '',
        ',["formaldehyde",.1]': '',
        'BRY88BBA15G': 'BRY88AA151K',
        'bry88bba15g': 'bry88aa151k',
    }
    for original, replacement in replacements.items():
        if original not in text:
            raise ValueError('Shared G1 page binding changed: ' + original)
        text = text.replace(original, replacement)
    return re.sub(r'\btvoc\b', 'voc_level', text).replace('TVOC', 'VOC').encode()
