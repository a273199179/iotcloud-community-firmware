(() => {
  document.addEventListener('miot-profile-show', event => {
    const {h, run, toast, confirm} = UI;
    const text = (zh, en) => I18N.lang === 'en' ? en : zh;
    const profile = h('select', {disabled: true},
      h('option', {value: '3pro'}, text('米家智能温湿度计 3 Pro', 'Mi Home Temperature and Humidity Monitor 3 Pro')),
      h('option', {value: 'shuse'}, text('树色空气检测仪（BLE）', 'Shuse Air Quality Monitor (BLE)')));
    const apply = h('button', {type: 'button', class: 'btn', disabled: true}, text('切换型号', 'Switch model'));
    let current;
    const readings = {
      '3pro': text('支持温度、湿度、CO₂、电量。', 'Reports temperature, humidity, CO₂ and battery level.'),
      shuse: text('支持温度、湿度、CO₂、甲醛（有对应传感器时）及 AQI（按当前 PM2.5 估算）。',
        'Reports temperature, humidity, CO₂, formaldehyde (with sensor) and AQI (estimated from current PM2.5).')
    };
    const description = h('p', {'aria-live': 'polite'});
    profile.onchange = () => {
      description.textContent = readings[profile.value];
      apply.disabled = profile.value === current;
    };
    command('mi_home_ble.profile.get').then(result => {
      current = profile.value = result.profile;
      profile.disabled = false;
      profile.onchange();
    }).catch(error => toast(error.message));
    apply.onclick = () => run(apply, async () => {
      const selected = profile.value;
      const title = text('切换米家型号', 'Switch Mi Home model');
      const body = text('切换会清除本机配对并重启。请在米家 App 删除旧设备，再添加新型号。',
        'Switching clears local pairing and restarts the device. Remove the old device in Mi Home and add the new model.');
      if (!await confirm({title, body, ok: title, danger: true})) return;
      const result = await command('mi_home_ble.profile.set', {profile: selected});
      if (result?.changed) {
        current = selected;
        profile.disabled = true;
        toast(text('已切换，设备正在重启', 'Model switched. Device restarting.'));
        setTimeout(() => location.reload(), 7000);
      }
    });
    event.target.after(h('div', {class: 'stack'},
      h('label', {}, text('米家设备型号', 'Mi Home device model'), profile), description,
      h('div', {class: 'form-actions'}, apply)));
  });
  const start = UI.start;
  UI.start = function (device) {
    const capabilities = device.capabilities;
    device.capabilities = function (caps) {
      capabilities?.call(this, caps);
      const actions = caps.actions || [];
      const page = document.querySelector('[data-settings-page="device"]');
      if (!actions.includes('mi_home_ble.unbind') || !page || page.querySelector('#miHomeBleSettings')) return;

      const {h, run, toast, confirm} = UI;
      const text = (zh, en) => I18N.lang === 'en' ? en : zh;
      const clear = h('button', {type: 'button', class: 'btn danger'}, text('清除配对', 'Clear pairing'));
      const wake = h('button', {type: 'button', class: 'btn'}, text('允许手机直连', 'Allow direct phone connection'));
      clear.onclick = () => run(clear, async () => {
        const title = text('清除配对', 'Clear pairing');
        const body = text('清除本机的米家蓝牙配对？', 'Clear this device’s Mi Home Bluetooth pairing?');
        if (!await confirm({title, body, ok: title, danger: true})) return;
        const result = await command('mi_home_ble.unbind');
        if (!result?.cleared) throw Error(text('清除配对失败', 'Failed to clear pairing'));
        toast(text('已清除米家配对', 'Mi Home pairing cleared'));
      });
      wake.onclick = () => run(wake, async () => {
        await command('mi_home_ble.wake');
        toast(text('请在两分钟内打开米家设备页', 'Open the device in Mi Home within two minutes'));
      });
      const sources = text('https://phicomm-io.github.io/guides/open-source-components.html',
        'https://phicomm-io.github.io/guides/en/open-source-components.html');
      page.append(h('section', {class: 'card stack', id: 'miHomeBleSettings'},
        h('h2', {}, text('米家蓝牙', 'Mi Home Bluetooth')),
        h('div', {class: 'form-actions'}, wake, clear),
        h('a', {href: sources, target: '_blank', rel: 'noopener noreferrer'}, text('开源使用说明', 'Open-source notices'))));
    };
    return start.call(this, device);
  };
})();
