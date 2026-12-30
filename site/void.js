'use strict';
const byId = id => document.getElementById(id);
const labels = [...document.querySelectorAll('[data-fa]')].map(el => [el,el.textContent]);
function language(fa) {
  document.documentElement.lang = fa ? 'fa' : 'en';
  document.documentElement.dir = fa ? 'rtl' : 'ltr';
  byId('lang').textContent = fa ? 'English' : 'فارسی';
  byId('lang').lang = fa ? 'en' : 'fa';
  for (const [el, en] of labels) el.textContent = fa ? el.dataset.fa : en;
  byId('msg').textContent = '';
  if (media) renderChecks(fa);
}
function renderChecks(fa) {
  const phases = {install:'نصب از دیسک زنده', installed:'بوت از دیسک نصب‌شده', restore:'بازیابی آفلاین', recovered:'بوت پس از بازیابی'};
  const list = byId('checks');
  list.dir = fa ? 'rtl' : 'ltr';
  list.replaceChildren();
  for (const {phase, firmware, checks} of media.results) {
    const li = document.createElement('li');
    const n = checks.length;
    li.textContent = fa ? phases[phase] + ' (' + firmware.toUpperCase() + ')، ' + n.toLocaleString('fa') + ' آزمون موفق'
      : firmware.toUpperCase() + ' / ' + phase + ' · ' + n + (n === 1 ? ' check' : ' checks') + ' passed';
    list.append(li);
  }
}
language(navigator.language.startsWith('fa'));
byId('lang').onclick = () => language(document.documentElement.lang !== 'fa');
byId('profile').onchange = e => { byId('group').textContent = e.target.value; };
if (media) {
  byId('id').textContent = media.name;
  byId('iso').href = 'downloads/' + media.name;
  byId('size').textContent = (media.bytes / 1e9).toFixed(2) + ' GB';
  byId('zip').href = 'downloads/voidkernel.zip';
  byId('digest').textContent = media.sha256;
  byId('copy').onclick = async () => {
    const fa = document.documentElement.lang === 'fa';
    try {
      await navigator.clipboard.writeText(media.sha256);
      byId('msg').textContent = fa ? 'هش کپی شد.' : 'Hash copied.';
    } catch {
      const range = document.createRange();
      range.selectNodeContents(byId('digest'));
      const selection = window.getSelection();
      selection.removeAllRanges(); selection.addRange(range);
      byId('msg').textContent = fa ? 'هش انتخاب شد. آن را کپی کنید.' : 'Hash selected. Use your copy shortcut.';
    }
  };
  for (const id of ['native','glass']) {
    const figure = byId(id);
    figure.querySelector('a').href = figure.querySelector('img').src = id+'.png';
    figure.hidden = false;
  }
  byId('missing').hidden = true;
  byId('bundle').hidden = false;
}

// A single static point cloud. Keep the center dark and bend the far side of the disk around it.
function eventHorizon(canvas) {
  const ctx = canvas.getContext('2d');
  if (!ctx) return;
  let seed = 792;
  function random() {
    seed = (Math.imul(seed,1664525) + 1013904223) >>> 0;
    return seed/4294967296;
  }
  ctx.translate(580,540);
  ctx.rotate(-0.28);
  ctx.globalCompositeOperation = 'lighter';
  function dot(x,y,size,light) {
    ctx.globalAlpha = Math.min(1,light);
    ctx.fillRect(x,y,size,size);
  }
  ctx.fillStyle = '#50cfff';
  for (let i=0; i<2600; i++) dot(random()*1200-600,random()*1200-600,random()*2.5,random()*.52);
  for (let r=0;r<235;r++) {
    const radius=226+random()**2*285;
    const start=random()*6.28;
    ctx.fillStyle = radius<244 ? '#49baff' : '#1085fc';
    for(let j=0;j<370;j++) {
      const angle=start+j*.0026;
      const rr=radius+random()**3*36;
      dot(Math.sin(angle)*rr,Math.cos(angle)*rr,random()*2.6, .32*(1-(radius-225)/300));
    }
  }
  for (let i=0;i<860;i++) {
    const radius=242+random()**1.6*468;
    const angle=random()*Math.PI*2;
    const amount=random()**2;
    ctx.fillStyle=radius<300?'#75dcff':'#1482f8';
    for(let j=0;j<210;j++) {
      const a=angle+j*.0029;
      const x=Math.cos(a)*radius;
      const edge=Math.sqrt(Math.max(0,228**2-x*x));
      let y=Math.sin(a)*radius*.208;
      y+= Math.sign(y)*Math.pow(edge/228,1.65)*185;
      y+= (random()-.5)*(random()**4*70+3);
      if (x*x+y*y>225*225) dot(x,y,random()*3,.35*amount);
    }
  }
  ctx.globalAlpha=1;
  for(const [color,width,alpha] of [['#108cff',36,.08],['#128cff',12,.25],['#54ccff',4,.68],['#dcfaff',1.5,1]]) {
    ctx.beginPath();ctx.arc(0,0,226,0,Math.PI*2);ctx.globalAlpha=alpha;
    ctx.strokeStyle=color;ctx.lineWidth=width;ctx.stroke();
  }
}
eventHorizon(document.querySelector('canvas'));
