const {test}=require('node:test'),assert=require('node:assert/strict');
const {JSDOM}=require('jsdom'),vm=require('node:vm');
const g1=process.env.PHICOMM_FIRMWARE_VARIANT==='g1';
const board=g1?'bry88aa':'bry88ab';
test(`${board} sensor scales, presence and OTA target`,()=>{
 const source=require('node:fs').readFileSync(`DAIKIN/generated/${board}/web.h`,'utf8');
 const html=require('node:zlib').gunzipSync(Buffer.from(source.match(/\{([^}]+)\}/)[1].split(',').map(Number))).toString();
 const dom=new JSDOM(html,{runScripts:'outside-only',url:'http://device.local'}),w=dom.window;
 try{
  let now=100;const ticks=[];w.TextEncoder=TextEncoder;w.TextDecoder=TextDecoder;w.scrollTo=()=>{};w.setTimeout=()=>0;w.setInterval=fn=>{ticks.push(fn);return ticks.length;};
  // UI.start is replaced below: sensor rendering must not issue network IO.
  w.fetch=()=>{throw Error('Unexpected network request in sensor-render fixture');};
  Object.defineProperty(w.performance,'now',{value:()=>now});
  const scripts=[...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m=>m[1]);
  scripts.forEach((source,i)=>{if(i===scripts.length-1)w.UI.start=dev=>{w.UI.device=dev;};vm.runInContext(source,dom.getInternalVMContext());});
  w.I18N.set('en');
  const state={sensors:{pm25:{valid:true,value:18,age_ms:100},temperature:{valid:true,value:24,age_ms:100},humidity:{valid:true,value:50,age_ms:100},tvoc:{valid:true,value:60,age_ms:100}},co2_warmup_seconds_remaining:30};
  if(g1){
   delete state.sensors.tvoc;
   state.sensors.voc_level={valid:true,value:2,age_ms:100};
  }
  w.UI.device.onStatus(state);
  const card=key=>w.document.querySelector(`[data-sensor="${key}"]`);
  assert.equal(card('formaldehyde').hidden,true);
  assert.equal(card('pm10').hidden,true,'PM10 is optional');
  assert.equal(w.document.querySelector('[data-indicator="formaldehyde"]'),null);
  assert.match(card('co2').textContent,/Warming up/);
  assert.ok(card('temperature').querySelector('.scale'));
  if(g1){
   assert.equal(w.UI.device.otaName,'daikin_BRY88AA151K.ota.bin.signed');
   assert.equal(card('tvoc'),null);
   w.UI.device.onStatus({...state,voc_warmup_seconds_remaining:245,sensors:{...state.sensors,voc_level:{valid:false}}});
   assert.match(card('voc_level').textContent,/Warming up/);
   w.UI.device.onStatus(state);
   assert.equal(card('voc_level').querySelector('.num').textContent,'2');
   assert.doesNotMatch(card('voc_level').textContent,/ppb/);
   assert.deepEqual([1,2,4].map(level=>w.UI.grade('voc_level',level).cls),['ok','warn','bad']);
   return;
  }
  assert.ok(card('tvoc').querySelector('.scale'),'native ppb ventilation reference has a scale');
  assert.match(card('tvoc').textContent,/Reference ≤300 ppb/);
  assert.equal(card('tvoc').querySelector('.badge').textContent,'Within reference');
  w.UI.device.onStatus({...state,indicator_enabled:true,sensors:{...state.sensors,pm10:{valid:true,value:32,age_ms:100},tvoc:{valid:true,value:301,age_ms:100}}});
  assert.equal(card('pm10').hidden,false);assert.equal(card('pm10').querySelector('.num').textContent,'32');
  assert.equal(card('pm10').parentElement,card('pm25').parentElement,'PM10 is an independent card in the same row');
  assert.ok(card('pm10').querySelector('.scale'));
  assert.equal(w.document.querySelectorAll('.metrics>.metric:not([hidden])').length,6);
  assert.equal(card('tvoc').querySelector('.badge').textContent,'Ventilate');
  assert.equal(w.UI.grade('tvoc',300).cls,'ok');
  assert.equal(w.UI.grade('tvoc',301).cls,'warn');
  assert.equal(w.UI.grade('pm10',120).cls,'ok');
  assert.equal(w.UI.grade('pm10',121).cls,'warn');
  assert.equal(w.UI.grade('pm25',60).cls,'ok');
  assert.equal(w.UI.grade('pm25',61).cls,'warn');
  assert.equal(w.document.querySelector('[data-indicator="tvoc"]').dataset.active,'true');
  now+=20000;for(const fn of ticks)fn();assert.equal(card('pm25').querySelector('.num').textContent,'—');
  assert.equal(card('pm10').querySelector('.num').textContent,'—');
  assert.equal(w.document.querySelector('[data-indicator="tvoc"]').dataset.active,'false');
  w.UI.device.onStatus({...state,sensors:{...state.sensors,formaldehyde:{valid:true,value:.012,age_ms:0}}});
  assert.equal(card('formaldehyde').hidden,false);assert.equal(card('formaldehyde').querySelector('.num').textContent,'0.012');
  assert.ok(w.document.querySelector('[data-indicator="formaldehyde"]'));assert.equal(w.document.querySelector('[data-indicator="tvoc"]'),null);
  assert.equal(w.UI.device.otaName,'daikin_BRY88AB151K.ota.bin.signed');
 }finally{dom.window.close();}
});
