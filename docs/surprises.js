/* Sahien — moments that arrive and leave. Imagined artwork, not observations.
   All state is local to this tab/session; no network calls, tracking, or sound. */
(() => {
  'use strict';
  const menu = document.getElementById('sahien-navigation');
  const nav = menu && menu.querySelector('nav');
  if (!nav) return; // The deliberately empty space never loads this file.
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)');
  const forced = window.matchMedia('(forced-colors: active)');
  // Eleven families of eight distinct encounters; the shuffled bag crosses page boundaries.
  // [identifier, renderer, visual/options, path, default color]
  const catalog = [
    // Living beings
    ['frog-parade','frogs'], ['butterfly','butterfly'], ['little-fly','glyph','🪰','drift'], ['songbird','glyph','🐦','drift'],
    ['snail','glyph','🐌','appear'], ['jellyfish','glyph','🪼','rise'], ['raven','glyph','🐦‍⬛','drift'], ['stag','glyph','🦌','drift'],
    // Growing and changing
    ['dandelion-seed','seed'], ['fallen-leaf','leaf'], ['cherry-blossom','glyph','🌸','fall'], ['seedling','glyph','🌱','appear'],
    ['evergreen','glyph','🌲','appear'], ['woodland-mushroom','glyph','🍄','appear'], ['sunflower','glyph','🌻','appear'], ['hibiscus','glyph','🌺','drift'],
    // Human play
    ['red-balloon','balloon'], ['little-plane','glyph','✈️','drift'], ['kite','glyph','🪁','rise'], ['sailboat','glyph','⛵','drift'],
    ['soap-bubbles','bubbles'], ['yo-yo','glyph','🪀','fall'], ['dice','glyph','🎲','appear'], ['musical-notes','glyph','♫','drift','#7a557d'],
    // Far beyond
    ['comet','comet'], ['unidentified-flying-object','ufo'], ['blue-planet','glyph','🌍','appear'], ['crescent-moon','glyph','🌙','rise'],
    ['shooting-star','glyph','🌠','drift'], ['ringed-planet','glyph','🪐','appear'], ['spiral-galaxy','glyph','🌌','appear'], ['eclipse','glyph','🌑','appear'],
    // Geometry
    ['circle','shape','circle'], ['diamond','shape','diamond'], ['triangle','shape','triangle'], ['square','shape','square'],
    ['pentagon','shape','pentagon'], ['hexagon','shape','hexagon'], ['octagon','shape','octagon'], ['interlocking-rings','shape','rings'],
    // Passing color
    ['rose-wash','wash','#dc7890'], ['aqua-wash','wash','#72ccd1'], ['amber-wash','wash','#efb864'], ['violet-wash','wash','#b39adb'],
    ['green-wash','wash','#91ba73'], ['indigo-wash','wash','#777fc5'], ['rainbow-wash','wash','rainbow'], ['coral-wash','wash','#ed947c'],
    // Air and water
    ['cloud','glyph','☁️','drift'], ['water-droplet','glyph','💧','fall'], ['snow-crystal','glyph','❄','fall','#6283aa'], ['quiet-lightning','glyph','ϟ','appear','#a48637'],
    ['drifting-mist','glyph','🌫️','drift'], ['water-ring','shape','circle','#477d97'], ['ocean-wave','glyph','🌊','drift'], ['small-whirlwind','glyph','🌪️','drift'],
    // Matter and earth
    ['pebble','glyph','🪨','appear'], ['crystal','glyph','💎','appear'], ['ancient-bone','glyph','🦴','appear'], ['seashell','glyph','🐚','appear'],
    ['mountain','glyph','⛰️','appear'], ['ember','glyph','🔥','rise'], ['sand-grain','glyph','◌','drift','#a88c60'], ['mineral-lattice','glyph','▧','appear','#697d7a'],
    // Symbols of the unspoken
    ['infinity','glyph','∞','appear','#587d6b'], ['question','glyph','?','appear','#83688c'], ['spiral','glyph','🌀','appear'], ['music-clef','glyph','𝄞','rise','#655d86'],
    ['hourglass','glyph','⏳','appear'], ['knot','glyph','🪢','appear'], ['watchful-eye','glyph','👁️','appear'], ['sun-wheel','glyph','☼','appear','#ad8439'],
    // Made things
    ['satellite','glyph','🛰️','drift'], ['gear','glyph','⚙','appear','#647880'], ['key','glyph','🗝️','rise'], ['idea','glyph','💡','appear'],
    ['open-book','glyph','📖','appear'], ['teacup','glyph','☕','appear'], ['clock','glyph','🕰️','appear'], ['white-dove','glyph','🕊️','drift'],
    // The tiny and unseen
    ['atom','glyph','⚛','appear','#7359a0'], ['microbe','glyph','🦠','drift'], ['dna','glyph','🧬','rise'], ['pollen','glyph','✺','drift','#b18c37'],
    ['spore','glyph','⁕','rise','#749163'], ['diatom-like-pattern','glyph','✳','appear','#4d8d91'], ['fractal','glyph','❋','appear','#9070a3'], ['photon','glyph','✦','drift','#ba923c']
  ];
  const byId = new Map(catalog.map(item => [item[0], item]));
  const palette = ['#b26b51','#547e95','#7e68a5','#658c70','#b49743','#a55673'];
  const range = (min, max) => min + Math.random() * (max - min);
  const pick = list => list[Math.floor(Math.random() * list.length)];
  const shuffle = list => {
    const result = [...list];
    for (let i = result.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [result[i], result[j]] = [result[j], result[i]];
    }
    return result;
  };
  const readSession = key => { try { return sessionStorage.getItem(key); } catch (_) { return null; } };
  const writeSession = (key, value) => { try { sessionStorage.setItem(key, value); } catch (_) {} };
  const bagKey = 'sahien-surprises-bag-v1';
  let bag = [];
  try {
    const saved = JSON.parse(readSession(bagKey) || '[]');
    if (Array.isArray(saved) && saved.length <= catalog.length && new Set(saved).size === saved.length && saved.every(id => byId.has(id))) bag = saved;
  } catch (_) {}
  let enabled = readSession('sahien-surprises-enabled') !== 'off';
  let nextTimer = 0, endTimer = 0;
  const layer = document.createElement('div');
  layer.className = 'sahien-surprise-layer';
  layer.setAttribute('aria-hidden','true');
  layer.setAttribute('inert','');
  document.body.appendChild(layer);

  const controls = document.createElement('div');
  controls.className = 'sahien-surprise-controls';
  const label = document.createElement('label');
  label.className = 'sahien-surprise-check';
  const check = document.createElement('input');
  check.type = 'checkbox';
  check.checked = enabled;
  label.append(check, document.createTextNode('Wandering surprises'));
  const invite = document.createElement('button');
  invite.type = 'button';
  invite.className = 'sahien-surprise-invite';
  invite.textContent = 'Invite a surprise';
  controls.append(label, invite);
  nav.appendChild(controls);

  const allowed = () => enabled && !reduce.matches && !forced.matches && !document.hidden;
  const typing = () => {
    const active = document.activeElement;
    return active && active.matches('textarea,input:not([type="checkbox"]):not([type="radio"]):not([type="button"]),[contenteditable="true"]');
  };
  const updateControls = () => {
    controls.hidden = reduce.matches || forced.matches;
    check.checked = enabled;
    invite.disabled = !enabled;
  };
  const clear = () => {
    clearTimeout(nextTimer); clearTimeout(endTimer);
    nextTimer = endTimer = 0;
    layer.replaceChildren();
  };
  const delay = first => {
    const chance = Math.random();
    if (first) return range(5,19);
    // Rare close succession, many irregular pauses, sometimes a long stretch of stillness.
    if (chance < .15) return range(2.5,7);
    if (chance < .40) return range(11,29);
    if (chance < .79) return range(30,65);
    return range(72,145);
  };
  const schedule = first => {
    clearTimeout(nextTimer);
    if (!allowed()) return;
    nextTimer = setTimeout(() => { if (typing()) schedule(true); else encounter(); }, delay(first)*1000);
  };
  let lastId = null;
  function take() {
    if (!bag.length) {
      bag = shuffle(catalog.map(item => item[0]));
      if (bag.length > 1 && bag[bag.length-1] === lastId) [bag[0],bag[bag.length-1]]=[bag[bag.length-1],bag[0]];
    }
    lastId = bag.pop();
    writeSession(bagKey, JSON.stringify(bag));
    return byId.get(lastId);
  }
  function encounter() {
    if (!allowed() || typing()) return schedule(true);
    clear();
    const item = take();
    const [id, type, visual, motion, color] = item;
    const random = Math.random();
    const intensity = random < .57 ? 'whisper' : random < .86 ? 'bright' : 'bold';
    const moment = document.createElement('div');
    moment.className = 'sahien-surprise-moment';
    moment.dataset.encounter = id;
    moment.dataset.intensity = intensity;
    layer.appendChild(moment);
    let lifetime = 0;
    function sprite(kind, seconds, start = 0, styles = {}) {
      const node = document.createElement('div');
      node.className = 'sahien-surprise-sprite sahien-surprise-' + kind;
      const props = {x:range(10,88)+'%', y:range(15,75)+'%', duration:seconds+'s', delay:start+'s', ...styles};
      for (const [key,value] of Object.entries(props)) node.style.setProperty('--'+key,value);
      moment.appendChild(node);
      lifetime = Math.max(lifetime, seconds+start);
      return node;
    }
    const linger = intensity === 'whisper' ? range(5,8) : intensity === 'bold' ? range(7,12) : range(6,10);
    switch(type) {
      case 'balloon': sprite('balloon',range(10,16),0,{x:range(8,76)+'%'}); break;
      case 'frogs': {
        const count = intensity==='bold' ? 5 : intensity==='whisper' ? 3 : 4;
        const duration = range(8,12);
        for (let i=0;i<count;i++) sprite('frog',duration+range(0,.6),i*range(.66,.88),{y:range(11,21)+'%',hop:range(.94,1.34)+'s'});
        break;
      }
      case 'butterfly': sprite('butterfly',range(8,13)); break;
      case 'seed': sprite('seed',range(11,16)); break;
      case 'leaf': sprite('leaf',range(9,14),0,{x:range(14,82)+'%'}); break;
      case 'comet': sprite('comet',range(5,8),0,{y:range(9,36)+'%'}); break;
      case 'ufo': sprite('ufo',range(8,13),0,{y:range(17,44)+'%'}); break;
      case 'bubbles': {
        const count=intensity==='bold'?6:intensity==='whisper'?2:4;
        const x=range(15,72);
        for(let i=0;i<count;i++) sprite('bubble',range(7,13),i*range(.35,.7),{x:(x+range(-9,9))+'%',size:range(22,44)+'px'});
        break;
      }
      case 'shape': {
        const node=sprite('geometry',linger,0,{color:motion||pick(palette),x:range(13,87)+'%',y:range(20,79)+'%'});
        node.dataset.form=visual; break;
      }
      case 'wash': {
        const node=sprite('wash',linger,0,{color:visual==='rainbow'?'#e5aaa6':visual,x:range(4,96)+'%',y:range(5,95)+'%'});
        if(visual==='rainbow') node.dataset.form='rainbow';
        break;
      }
      case 'glyph': {
        const node=sprite('glyph',linger,0,{color:color||pick(palette)});
        node.dataset.motion=motion; node.textContent=visual;
        break;
      }
    }
    endTimer = setTimeout(() => { layer.replaceChildren(); endTimer=0; schedule(false); }, (lifetime+.35)*1000);
  }
  function reset() { clear(); updateControls(); if(allowed()) schedule(true); }
  check.addEventListener('change', () => {
    enabled = check.checked;
    writeSession('sahien-surprises-enabled',enabled?'on':'off');
    reset();
  });
  invite.addEventListener('click', () => {
    if(!allowed()) return;
    menu.open=false;
    const summary=menu.querySelector('summary');
    if(summary) summary.focus({preventScroll:true});
    encounter();
  });
  document.addEventListener('visibilitychange',reset);
  document.addEventListener('focusin',()=>{if(typing()){clear();schedule(true);}});
  window.addEventListener('pagehide',clear);
  window.addEventListener('pageshow',reset);
  for(const preference of [reduce,forced]) {
    if(preference.addEventListener) preference.addEventListener('change',reset);
    else if(preference.addListener) preference.addListener(reset);
  }
  reset();
})();
