(() => {
  'use strict';

  const SEOUL = { name: '서울', tz: 'Asia/Seoul', lat: 37.5665, lon: 126.978, wx: ['sun', 2, '맑음'] };
  const CITIES = [
    { id: 'nyc', name: '뉴욕', tz: 'America/New_York', lat: 40.7128, lon: -74.006, code: 'JFK', wx: ['snow', -1, '눈'] },
    { id: 'la', name: 'LA', tz: 'America/Los_Angeles', lat: 34.0522, lon: -118.2437, code: 'LAX', wx: ['sun', 18, '맑음'], batchim: false },
    { id: 'tor', name: '토론토', tz: 'America/Toronto', lat: 43.6532, lon: -79.3832, code: 'YYZ', wx: ['cloud', -4, '흐림'] },
    { id: 'lon', name: '런던', tz: 'Europe/London', lat: 51.5074, lon: -0.1278, code: 'LHR', wx: ['rain', 8, '비'] },
    { id: 'par', name: '파리', tz: 'Europe/Paris', lat: 48.8566, lon: 2.3522, code: 'CDG', wx: ['cloud', 7, '흐림'] },
    { id: 'ber', name: '베를린', tz: 'Europe/Berlin', lat: 52.52, lon: 13.405, code: 'BER', wx: ['cloud', 2, '흐림'] },
    { id: 'syd', name: '시드니', tz: 'Australia/Sydney', lat: -33.8688, lon: 151.2093, code: 'SYD', wx: ['sun', 26, '맑음'] },
    { id: 'tyo', name: '도쿄', tz: 'Asia/Tokyo', lat: 35.6762, lon: 139.6503, code: 'NRT', wx: ['sun', 10, '맑음'] },
    { id: 'pus', name: '부산', tz: 'Asia/Seoul', lat: 35.1796, lon: 129.0756, code: 'PUS', wx: ['sun', 9, '맑음'], domestic: true },
    { id: 'usn', name: '울산', tz: 'Asia/Seoul', lat: 35.5384, lon: 129.3114, code: 'USN', wx: ['sun', 7, '맑음'], domestic: true },
    { id: 'kwj', name: '광주', tz: 'Asia/Seoul', lat: 35.1595, lon: 126.8526, code: 'KWJ', wx: ['cloud', 5, '흐림'], domestic: true },
    { id: 'cju', name: '제주', tz: 'Asia/Seoul', lat: 33.4996, lon: 126.5312, code: 'CJU', wx: ['rain', 11, '비'], domestic: true },
  ];
  const DAY = 86400000;
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)');
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const root = document.documentElement;
  const isClassic = () => root.dataset.theme === 'classic';
  let city = CITIES[0];

  const fmts = {};
  const fmt = (tz, kind) => {
    const key = tz + kind;
    if (!fmts[key]) {
      const o = { timeZone: tz };
      if (kind === 'time') Object.assign(o, { hour: 'numeric', minute: '2-digit', hour12: true });
      if (kind === 'date') Object.assign(o, { month: 'long', day: 'numeric', weekday: 'short' });
      if (kind === 'wall') Object.assign(o, { year: 'numeric', month: 'numeric', day: 'numeric', hour: 'numeric', minute: 'numeric', hourCycle: 'h23' });
      fmts[key] = new Intl.DateTimeFormat(kind === 'wall' ? 'en-US' : 'ko-KR', o);
    }
    return fmts[key];
  };
  const wall = (t, tz) => {
    const p = {};
    for (const x of fmt(tz, 'wall').formatToParts(t)) p[x.type] = x.value;
    return { y: +p.year, m: +p.month, d: +p.day, h: +p.hour % 24, mi: +p.minute };
  };
  const offsetMs = (t, tz) => {
    const w = wall(t, tz);
    return Date.UTC(w.y, w.m - 1, w.d, w.h, w.mi) - Math.floor(t / 60000) * 60000;
  };
  const zoned = (y, m, d, h, mi, tz) => {
    const guess = Date.UTC(y, m - 1, d, h, mi);
    let t = guess - offsetMs(guess, tz);
    t = guess - offsetMs(t, tz);
    return t;
  };
  const timeParts = (t, tz) => {
    let period = '', clock = '';
    for (const x of fmt(tz, 'time').formatToParts(t)) {
      if (x.type === 'dayPeriod') period = x.value;
      else if (x.type === 'hour' || x.type === 'minute' || (x.type === 'literal' && x.value === ':')) clock += x.value;
    }
    return { period, clock };
  };
  const plain = (t, tz) => { const p = timeParts(t, tz); return `${p.period} ${p.clock}`; };
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

  const batchim = (word, override) => {
    if (override !== undefined) return override;
    const c = word.charCodeAt(word.length - 1);
    return c >= 0xac00 && c <= 0xd7a3 && (c - 0xac00) % 28 !== 0;
  };
  const josa = (c, withB, without) => c.name + (batchim(c.name, c.batchim) ? withB : without);

  const km = (a, b) => {
    const r = Math.PI / 180, R = 6371;
    const dLat = (b.lat - a.lat) * r, dLon = (b.lon - a.lon) * r;
    const h = Math.sin(dLat / 2) ** 2 + Math.cos(a.lat * r) * Math.cos(b.lat * r) * Math.sin(dLon / 2) ** 2;
    return 2 * R * Math.asin(Math.sqrt(h));
  };

  // 해 뜨고 지는 때를 태양 고도 근사식으로 구해요 (균시차 무시, 오차 약 15분)
  const phase = (t, c) => {
    const rad = Math.PI / 180;
    const day = (t - Date.UTC(new Date(t).getUTCFullYear(), 0, 1)) / DAY;
    const decl = -23.44 * Math.cos(2 * Math.PI * (day + 10) / 365) * rad;
    const x = (Math.sin(-0.833 * rad) - Math.sin(c.lat * rad) * Math.sin(decl)) / (Math.cos(c.lat * rad) * Math.cos(decl));
    const halfDay = Math.acos(Math.max(-1, Math.min(1, x))) / rad / 15;
    const d = new Date(t);
    const solar = (d.getUTCHours() + d.getUTCMinutes() / 60 + c.lon / 15 + 24) % 24;
    if (Math.abs(solar - (12 - halfDay)) <= 0.75) return 'dawn';
    if (Math.abs(solar - (12 + halfDay)) <= 0.75) return 'dusk';
    return Math.abs(solar - 12) < halfDay ? 'day' : 'night';
  };

  // 두 도시 시계는 앱 위젯처럼 일출·일몰이 아니라 현지 6시·18시로 낮밤을 나눠요
  const clockNight = (t, c) => { const { h } = wall(t, c.tz); return h >= 18 || h < 6; };

  const wxIcon = (c, night) => {
    const id = c.wx[0] === 'sun' && night ? 'moon' : c.wx[0];
    return `<svg class="i-cl" width="18" height="18" aria-hidden="true"${id === 'moon' ? ' style="color:#F2B52E"' : ''}><use href="#i-${id}"/></svg>`;
  };

  const status = (t) => {
    const w = wall(t, city.tz);
    const h = w.h;
    if (h >= 23 || h < 7) return { sleep: true, text: '수면 중' };
    const wd = new Date(Date.UTC(w.y, w.m - 1, w.d)).getUTCDay();
    const weekend = wd === 0 || wd === 6;
    if ((h >= 7 && h < 9) || (h >= 12 && h < 13)) return { text: '식사' };
    if (h >= 9 && h < 18) return { text: weekend ? '여가생활' : '일' };
    if (h >= 18 && h < 20) return { text: '운동' };
    return { text: '휴식' };
  };

  // 날씨 카드: [하늘 위, 하늘 아래], 언덕
  const SKY = {
    sun: { dawn: ['#7E8FCB', '#F5C6B4'], day: ['#8EC5EE', '#DDF1FB'], dusk: ['#5E6AAE', '#F0A48C'], night: ['#18244A', '#33467E'] },
    cloud: { dawn: ['#8E96B8', '#E6C9C0'], day: ['#A9BED2', '#E4ECF2'], dusk: ['#6E7099', '#D3A49A'], night: ['#262E48', '#424C6C'] },
    rain: { dawn: ['#6F7B9E', '#B9B7C4'], day: ['#7F98B4', '#C6D3DF'], dusk: ['#585C82', '#A88E96'], night: ['#1A2138', '#323C58'] },
    snow: { dawn: ['#9AA6CC', '#EED9D6'], day: ['#BCD0E4', '#F2F6FA'], dusk: ['#7C80AE', '#E1C3C0'], night: ['#2A3558', '#4E5D86'] },
  };
  const HILL = { dawn: '#E4CDB8', day: '#CFE2B4', dusk: '#CDA9A4', night: '#2C3A63' };
  const HILL_SNOW = { dawn: '#F6EEEA', day: '#F7F9FC', dusk: '#EBDCDA', night: '#C3CCE2' };
  const pose = (c, ph) => {
    const h = wall(Date.now(), c.tz).h;
    if (h >= 22 || h < 7) return 'sleep';
    if (c.wx[0] === 'rain') return 'wet';
    if (c.wx[0] === 'snow') return 'snow-scarf';
    return c.wx[0] === 'sun' && ph === 'day' ? 'wave-sun' : 'base';
  };
  const half = (side, person, name, c) => {
    const w = c.wx[0], ph = phase(Date.now(), c), [a, b] = SKY[w][ph];
    const fall = w === 'rain' || w === 'snow' ? `<div class="pc ${w}"></div>` : '';
    let art;
    if (isClassic()) {
      const icon = w === 'sun' && ph === 'night' ? 'moon' : w;
      art = `<svg class="ci" aria-hidden="true"><use href="#i-${icon}"/></svg><div class="cl" style="color:${ph === 'day' ? '#1C1C1E' : '#fff'}">${name} · ${esc(c.name)}<span>${c.wx[1]}°</span></div>`;
    } else {
      const sky = w === 'sun' ? { day: 'sun', night: 'moon' }[ph] || 'halfsun' : w;
      const p = pose(c, ph);
      art = `<img class="sky" src="/assets/gyeonu/weather-${sky}.webp" alt=""><div class="hill" style="background:${(w === 'snow' ? HILL_SNOW : HILL)[ph]}"></div><img class="ch ${p}" src="/assets/gyeonu/${person}-${p}.webp" alt="">`;
    }
    return `<div class="half ${side} ph-${ph}" style="background:linear-gradient(${a}, ${b} 78%)">${fall}${art}</div>`;
  };
  let wxKey = '', wxNear = !('IntersectionObserver' in window);
  const renderWeatherCard = () => {
    const box = $('#wx-halves');
    if (!box || !wxNear) return;
    const now = Date.now();
    const key = [root.dataset.theme, city.id, phase(now, city), phase(now, SEOUL), wall(now, city.tz).h, wall(now, SEOUL.tz).h].join();
    if (key === wxKey) return;
    wxKey = key;
    const w = city.wx[0], alert = w === 'rain' || w === 'snow';
    const asleep = pose(city, '') === 'sleep';
    const kind = w === 'snow' ? '눈이' : '비가', care = w === 'snow' ? '따뜻하게 입으라고' : '우산 챙기라고';
    const bub = alert && !isClassic()
      ? `<div class="bub"><div class="b1">${asleep ? `성훈이 일어나면 ${kind} 와요` : `성훈이 있는 곳에 ${kind} 와요!`}<br>${care} 보내요</div><div class="b2">${asleep ? '성훈 시간 오전 7시에 도착해요' : '지금 보내면 바로 도착해요'}<span>보내기</span></div></div>` : '';
    box.className = bub ? 'has-bub' : '';
    box.innerHTML = half('l', 'gyeonu', '성훈', city) + half('r', 'jiknyeo', '지민', SEOUL) + bub;
    const fc = $('#fc');
    fc.hidden = !alert;
    fc.children[1].textContent = `${city.name} ${rainText()}`;
  };
  const rainText = () => `오후 2–5시 ${city.wx[0] === 'snow' ? '눈 80%' : '비 61%'}`;

  // live clocks
  let lastMinute = -1;
  let lastDay = null;
  const tick = (force) => {
    const now = Date.now();
    const minute = Math.floor(now / 60000);
    if (!force && minute === lastMinute) return;
    lastMinute = minute;
    if (typeof todayBase === 'function' && lastDay !== null && todayBase() !== lastDay) { renderCalendar(); renderLetter(); }
    const tzOf = (k) => (k === 'home' ? SEOUL.tz : city.tz);
    $$('[data-clock]').forEach((el) => {
      const p = timeParts(now, tzOf(el.dataset.clock));
      el.innerHTML = `<small>${p.period}</small>${p.clock}`;
    });
    $$('[data-clock-app]').forEach((el) => {
      const p = timeParts(now, tzOf(el.dataset.clockApp));
      el.innerHTML = `<span class="p">${p.period}</span><span class="n">${p.clock}</span>`;
    });
    $$('[data-clock-plain]').forEach((el) => { el.textContent = plain(now, tzOf(el.dataset.clockPlain)); });
    $$('[data-clock-short]').forEach((el) => { el.textContent = timeParts(now, tzOf(el.dataset.clockShort)).clock; });
    $$('[data-date]').forEach((el) => { el.textContent = fmt(tzOf(el.dataset.date), 'date').format(now); });
    const st = status(now);
    $$('[data-status]').forEach((el) => { el.textContent = st.text; });
    $$('[data-tone]').forEach((el) => { el.classList.toggle('night', clockNight(now, el.dataset.tone === 'home' ? SEOUL : city)); });
    $$('[data-wx-icon]').forEach((el) => {
      const c = el.dataset.wxIcon === 'home' ? SEOUL : city;
      el.innerHTML = wxIcon(c, el.closest('.clock') ? clockNight(now, c) : phase(now, c) === 'night');
    });
    const hs = $('#hd-sub');
    if (hs) {
      const mins = Math.abs(Math.round((offsetMs(now, city.tz) - offsetMs(now, SEOUL.tz)) / 60000));
      const h = Math.floor(mins / 60), m = mins % 60;
      const diff = mins === 0 ? '' : m === 0 ? `시차 ${h}시간` : h === 0 ? `시차 ${m}분` : `시차 ${h}시간 ${m}분`;
      hs.textContent = [isClassic() ? '46일째' : '만난 지 46일째', diff].filter(Boolean).join(isClassic() ? ', ' : ' · ');
    }
    renderWeatherCard();
  };

  let globeMeta = null;
  const AVATAR = { jiknyeo: ['i-avw', '지민'], gyeonu: ['i-avm', '성훈'], couple: [null, '지민·성훈'] };
  const renderGlobe = () => {
    const img = $('#globe-img');
    const box = $('#globe-pins');
    if (!img || !box) return;
    const lap = Math.floor(Math.round(km(SEOUL, city)) * 100 / 40075);
    $('#st-km').textContent = `${Math.round(km(SEOUL, city)).toLocaleString('ko-KR')} km`;
    $('#st-lap').textContent = `${lap < 1000 ? `${Math.floor(lap / 100)}.${String(lap % 100).padStart(2, '0')}` : Math.floor(lap / 100)}바퀴`;
    const src = `/assets/globe/${city.id}.webp`;
    if (!img.src.endsWith(src)) img.src = src;
    const meta = globeMeta && globeMeta[city.id];
    box.innerHTML = meta ? meta.pins.map((p) => {
      const [sym, nm] = AVATAR[p.kind];
      const fig = sym ? `<svg viewBox="0 0 100 100"><use href="#${sym}"/></svg>` : '';
      return `<div class="pin ${p.side}" style="left:${p.x}%;top:${p.y}%"><span class="av ${p.kind}">${fig}</span><span class="nm">${nm}</span></div>`;
    }).join('') : '';
  };
  let globeAsked = false;
  const loadGlobe = () => {
    if (globeAsked || !isClassic()) return;
    globeAsked = true;
    fetch('/assets/globe/cards.json').then((r) => r.json()).then((m) => { globeMeta = m; renderGlobe(); }).catch(() => {});
  };
  loadGlobe();

  const renderCity = () => {
    $$('[data-city-name]').forEach((el) => { el.textContent = city.name; });
    $$('[data-city-topic]').forEach((el) => { el.textContent = `${josa(city, '은', '는')} 지금`; });
    $$('[data-wx-temp]').forEach((el) => { el.textContent = `${(el.dataset.wxTemp === 'home' ? SEOUL : city).wx[1]}°`; });
    $$('#city-chips .chip').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.id === city.id)));
    const k = $('#km');
    if (k) k.textContent = Math.round(km(SEOUL, city)).toLocaleString('ko-KR');
    renderGlobe();
    $('#f-from').textContent = city.domestic ? 'GMP' : 'ICN';
    $('#f-to').textContent = city.code;
    flight.dur = Math.round((km(SEOUL, city) / 800 * 60 + 35) / 10) * 10;
    flight.draw();
    renderCalendar();
    tick(true);
  };

  const chips = $('#city-chips');
  if (chips) {
    const add = (label, list) => {
      const g = document.createElement('span');
      g.className = 'grp';
      g.textContent = label;
      chips.appendChild(g);
      list.forEach((c) => {
        const b = document.createElement('button');
        b.type = 'button';
        b.className = 'chip';
        b.dataset.id = c.id;
        b.textContent = c.name;
        b.addEventListener('click', () => { city = c; renderCity(); });
        chips.appendChild(b);
      });
    };
    add('해외', CITIES.filter((c) => !c.domestic));
    add('국내', CITIES.filter((c) => c.domestic));
  }

  // calendar (sample data relative to today, Seoul dates)
  const TRIP = [12, 15];
  const SAMPLE = [
    { who: 'jiknyeo', title: '필라테스', h: 17, d: 0 },
    { who: 'gyeonu', title: '아침 러닝', h: 6, d: 0 },
    { who: 'both', title: '영상통화', h: 22, d: 2 },
    { who: 'gyeonu', title: '요가', h: 17, d: 1 },
    { who: 'gyeonu', title: '발표', h: 10, d: 5 },
    { who: 'jiknyeo', title: '친구 저녁 약속', h: 19, d: 9 },
  ];
  let EVENTS = {};
  const buildEvents = () => {
    const base = todayBase();
    const map = {};
    SAMPLE.forEach((e) => {
      const tz = e.who === 'gyeonu' ? city.tz : SEOUL.tz;
      const p = ymd(base + e.d * DAY);
      const inst = zoned(p.y, p.m, p.d, e.h, 0, tz);
      const w = wall(inst, SEOUL.tz);
      const off = Math.round((Date.UTC(w.y, w.m - 1, w.d) - base) / DAY);
      (map[off] = map[off] || []).push({ ...e, inst });
    });
    Object.values(map).forEach((l) => l.sort((x, y) => x.inst - y.inst));
    return map;
  };
  let selected = 0;
  const ymd = (t) => { const d = new Date(t); return { y: d.getUTCFullYear(), m: d.getUTCMonth() + 1, d: d.getUTCDate(), wd: d.getUTCDay() }; };
  const todayBase = () => { const w = wall(Date.now(), SEOUL.tz); return Date.UTC(w.y, w.m - 1, w.d); };
  const WD = ['일', '월', '화', '수', '목', '금', '토'];
  const WDF = WD.map((w) => `${w}요일`);
  const AV = { jiknyeo: '<span class="avt jiknyeo"><svg aria-hidden="true"><use href="#i-avw"/></svg></span>', gyeonu: '<span class="avt gyeonu"><svg aria-hidden="true"><use href="#i-avm"/></svg></span>' };

  function renderCalendar() {
    const cal = $('#cal');
    if (!cal) return;
    const today = todayBase();
    lastDay = today;
    EVENTS = buildEvents();
    const start = today - ymd(today).wd * DAY;
    const end = start + 27 * DAY;
    const a = ymd(start), b = ymd(end);
    $('#cal-title').textContent = `${ymd(today).m}월`;
    const dd = `D-${TRIP[0]}`;
    const cap = $('#hd-cap');
    if (cap) cap.textContent = `데이트 ${dd}`;
    $('#dday').textContent = `데이트 ${dd}`;
    $$('[data-dday]').forEach((el) => { el.textContent = dd; });
    const td = ymd(today + TRIP[0] * DAY);
    $$('[data-trip-date]').forEach((el) => { el.textContent = `${td.m}월 ${td.d}일, ${city.name}`; });
    let html = `<div class="wds" aria-hidden="true">${WD.map((w) => `<span>${w}</span>`).join('')}</div>`;
    const first = Math.round((start - today) / DAY);
    for (let week = first; week < first + 28; week += 7) {
      html += '<div class="wk">';
      for (let off = week; off < week + 7; off++) {
        const p = ymd(today + off * DAY);
        const trip = off >= TRIP[0] && off <= TRIP[1];
        const evs = EVENTS[off] || [];
        const cls = `day${off < 0 ? ' past' : off === 0 ? ' today' : ''}`;
        const chipsHtml = evs.slice(0, 2).map((e) => `<span class="ec ${e.who}" aria-hidden="true">${esc(e.title)}</span>`).join('');
        const label = `${p.m}월 ${p.d}일${off === 0 ? ', 오늘' : ''}${trip ? ', 데이트' : ''}${evs.length ? `, 일정 ${evs.length}개` : ''}`;
        html += `<button type="button" class="${cls}" data-off="${off}" aria-pressed="${off === selected}" aria-label="${label}"><span class="n">${p.d}</span>${chipsHtml}</button>`;
      }
      const from = Math.max(week, TRIP[0]), to = Math.min(week + 6, TRIP[1]);
      if (from <= to) html += `<div class="trip${from === TRIP[0] ? ' s' : ''}${to === TRIP[1] ? ' e' : ''}" aria-hidden="true" style="left:${(from - week) / 7 * 100}%;width:${(to - from + 1) / 7 * 100}%">1번째 데이트<i> · ${esc(city.name)}</i></div>`;
      html += '</div>';
    }
    cal.innerHTML = html;
    renderAgenda();
  }

  function renderAgenda() {
    const today = todayBase();
    const t = today + selected * DAY;
    const p = ymd(t);
    const trip = selected >= TRIP[0] && selected <= TRIP[1];
    const evs = EVENTS[selected] || [];
    const count = evs.length + (trip ? 1 : 0);
    const head = `<div class="ag-h"><h4>${p.d}일 ${WDF[p.wd]}</h4>${count ? `<span class="t-sec">일정 ${count}개</span>` : ''}</div>`;
    let rows = '';
    if (trip) {
      rows += `<div class="ev-row"><span class="ibox"><svg aria-hidden="true"><use href="#i-plane"/></svg></span><div class="tx"><div class="tt">1번째 데이트 · ${esc(city.name)}</div><div class="dt">함께</div></div><div class="tm"><b>${selected - TRIP[0] + 1}일째</b></div></div>`;
    }
    rows += evs.map((e) => {
      const w = wall(e.inst, city.tz);
      const day = w.y === p.y && w.m === p.m && w.d === p.d ? '' : `${w.d}일 `;
      const av = e.who === 'both' ? `<span class="avt pair">${AV.jiknyeo}${AV.gyeonu}</span>` : AV[e.who];
      const owner = e.who === 'jiknyeo' ? '나' : e.who === 'gyeonu' ? '성훈' : '함께';
      return `<div class="ev-row">${av}<div class="tx"><div class="tt">${esc(e.title)}</div><div class="dt">${owner}</div></div><div class="tm"><b>${plain(e.inst, SEOUL.tz)}</b><span>성훈 ${day}${plain(e.inst, city.tz)}</span></div></div>`;
    }).join('');
    $('#agenda').innerHTML = `${head}${rows || '<p class="empty">일정 없음</p>'}`;
  }

  const cal = $('#cal');
  if (cal) cal.addEventListener('click', (e) => {
    const b = e.target.closest('.day');
    if (!b) return;
    selected = +b.dataset.off;
    $$('.day', cal).forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
    renderAgenda();
  });

  // flight loop
  const flight = {
    dur: 0, running: false, visible: false, seen: !('IntersectionObserver' in window), t0: performance.now(),
    path: $('#f-path'), done: $('#f-done'), plane: $('#f-plane'), rider: $('#f-rider'), status: $('#f-status'),
    progress(now) {
      if (reduce.matches) return 0.6;
      const cycle = 16000, fly = 13000;
      const x = (now - this.t0) % cycle;
      return Math.min(1, x / fly);
    },
    // 도착 시각은 고정 샘플 항공편 값. 루프는 남은 시간만 줄임
    arrive() {
      const p = ymd(todayBase());
      return zoned(p.y, p.m, p.d, 14, 0, SEOUL.tz) + this.dur * 60000;
    },
    draw(now = performance.now()) {
      if (!this.path) return;
      const p = this.progress(now);
      const L = this.path.getTotalLength();
      const pt = this.path.getPointAtLength(L * p);
      const nx = this.path.getPointAtLength(Math.min(L, L * p + 1));
      const pv = this.path.getPointAtLength(Math.max(0, L * p - 1));
      const ang = Math.atan2(nx.y - pv.y, nx.x - pv.x) * 180 / Math.PI + 90;
      this.plane.setAttribute('transform', `translate(${pt.x} ${pt.y}) rotate(${ang})`);
      this.rider.setAttribute('transform', `translate(${pt.x} ${pt.y}) rotate(${(ang - 90) * 0.3})`);
      this.done.style.strokeDasharray = `${L}`;
      this.done.style.strokeDashoffset = `${L * (1 - p)}`;
      const left = Math.round(this.dur * (1 - p) / 10) * 10;
      const tail = `${plain(this.arrive(), city.tz)} 도착`;
      let text;
      if (p >= 1) text = '도착했을 거예요';
      else if (left <= 0) text = `곧 착륙해요 · ${tail}`;
      else text = `착륙까지 ${left >= 60 ? `${Math.floor(left / 60)}시간` : ''}${left >= 60 && left % 60 ? ' ' : ''}${left % 60 ? `${left % 60}분` : ''} · ${tail}`;
      if (this.status.textContent !== text) this.status.textContent = text;
    },
    loop() {
      if (!this.visible || reduce.matches || document.hidden) { this.running = false; return; }
      this.running = true;
      this.draw();
      requestAnimationFrame(() => this.loop());
    },
    sprite() {
      this.rider.innerHTML = isClassic() || !this.seen ? '' : '<image href="/assets/gyeonu/rider-jiknyeo.webp" x="-34" y="-46" width="68" height="55"/>';
    },
    kick() { if (!this.running) this.loop(); },
  };

  // miss-you, weather, photo notifications
  const stack = $('#stack');
  let sentOnce = false;
  const send = (kind) => {
    if (!stack) return;
    sentOnce = true;
    $('#stack-hint').hidden = true;
    const n = document.createElement('div');
    n.className = 'noti';
    let body;
    if (kind === 'miss') body = '<b>지민</b><p>보고싶어</p>';
    else if (kind === 'photo') body = '<b>지민</b><p>사진이 도착했어요</p>';
    else {
      const umb = city.wx[0] === 'rain' || city.wx[0] === 'snow';
      const memo = city.wx[0] === 'rain' ? '우산 챙겨!' : city.wx[0] === 'snow' ? '따뜻하게 입고 나가!' : '좋은 하루 보내!';
      const sentence = umb ? `${city.name} ${rainText()}` : `${city.name} ${city.wx[2]} ${city.wx[1]}°`;
      body = `<b>지민</b><p><span class="sub2">${umb ? '우산 알림' : '날씨 알림'} · ${esc(sentence)}</span>\n${memo}</p>`;
    }
    const lead = kind === 'photo' ? '<span class="ph" aria-hidden="true"></span>' : '<img src="/assets/brand/app-icon-176.webp" alt="" width="34" height="34">';
    n.innerHTML = `${lead}<div>${body}</div><span class="when">지금</span>`;
    stack.prepend(n);
    while (stack.children.length > 3) stack.lastElementChild.remove();
  };
  $$('[data-send]').forEach((b) => b.addEventListener('click', () => send(b.dataset.send)));

  // daily question
  const qBody = $('#q-body'), reset = $('#q-reset');
  const ANSWER_BYTES = 600;
  const ENC = new TextEncoder();
  const GYEONU_ANSWER = '너 보러 가기';
  const lockRow = (t) => `<div class="qlock" aria-label="잠김, ${t}"><span><svg aria-hidden="true"><use href="#i-lock"/></svg>${t}</span></div>`;
  const renderQuestion = (state = 'waitingMe', mine = '') => {
    if (!qBody) return;
    if (state === 'waitingMe') {
      qBody.innerHTML = `<div class="qline">${AV.gyeonu}성훈이 답했어요<span class="tr">오전 9:12</span></div>${lockRow('내가 답하면 보여요')}<button type="button" class="capbtn" id="q-go">답하고 성훈의 답 보기</button>`;
      reset.hidden = true;
      $('#q-go').addEventListener('click', () => renderQuestion('compose'));
    } else if (state === 'compose') {
      qBody.innerHTML = `<textarea class="qarea" id="q-in" placeholder="내 답을 적어 보세요" aria-label="내 답"></textarea><div class="qcnt" id="q-cnt">0/600</div><button type="button" class="capbtn" id="q-send" disabled>답하기</button>`;
      const inp = $('#q-in'), btn = $('#q-send');
      inp.focus({ preventScroll: true });
      inp.addEventListener('input', () => {
        let v = inp.value;
        let n = ENC.encode(v).length;
        if (n > ANSWER_BYTES) {
          const bytes = ENC.encode(v);
          let cut = ANSWER_BYTES;
          while (cut > 0 && (bytes[cut] & 0xc0) === 0x80) cut--;
          v = new TextDecoder().decode(bytes.subarray(0, cut));
          n = cut;
          inp.value = v;
        }
        $('#q-cnt').textContent = `${n}/${ANSWER_BYTES}`;
        btn.disabled = !v.trim();
      });
      btn.addEventListener('click', () => renderQuestion('revealed', inp.value.trim()));
    } else {
      qBody.innerHTML = `<div class="reveal-in" style="display:grid;gap:10px"><div class="qa jiknyeo"><div class="qline">${AV.jiknyeo}나<span class="tr">${plain(Date.now(), SEOUL.tz)}</span></div><div class="qans mine">${esc(mine)}</div></div><div class="qa gyeonu"><div class="qline">${AV.gyeonu}성훈<span class="tr">오전 9:12</span></div><div class="qans">${GYEONU_ANSWER}</div></div><div class="qnote">우리 문답집에 3번째로 담겼어요</div></div>`;
      reset.hidden = false;
    }
  };
  if (qBody) {
    reset.addEventListener('click', () => renderQuestion());
    renderQuestion();
  }
  function renderLetter() {
    const ld = $('#letter-date');
    if (ld) { const p = ymd(todayBase() + 8 * DAY); ld.textContent = `${p.m}월 ${p.d}일에 열려요`; }
  }
  renderLetter();

  // bucket list
  $$('.todo').forEach((b) => b.addEventListener('click', () => b.setAttribute('aria-pressed', String(b.getAttribute('aria-pressed') !== 'true'))));

  // header, dock, reveal, visibility
  const top = $('#top');
  const onScroll = () => top && top.classList.toggle('scrolled', window.scrollY > 8);
  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();

  if ('IntersectionObserver' in window) {
    root.classList.add('rvon');
    const rv = new IntersectionObserver((entries) => {
      entries.forEach((en) => { if (en.isIntersecting) { en.target.classList.add('in'); rv.unobserve(en.target); } });
    }, { rootMargin: '0px 0px -8% 0px' });
    $$('.rv').forEach((el) => rv.observe(el));

    const dock = $('#dock');
    const ctaSeen = new Set();
    const ctaObs = new IntersectionObserver((entries) => {
      entries.forEach((en) => { if (en.isIntersecting) ctaSeen.add(en.target); else ctaSeen.delete(en.target); });
      if (dock) dock.classList.toggle('hide', ctaSeen.size > 0);
    });
    ['#hero-cta', '#end-cta'].forEach((s) => { const el = $(s); if (el) ctaObs.observe(el); });

    const fl = $('#flight');
    if (fl) new IntersectionObserver(([en]) => { flight.visible = en.isIntersecting; if (en.isIntersecting) flight.kick(); }).observe(fl);

    const once = (el, margin, run) => {
      if (!el) return;
      const o = new IntersectionObserver(([en]) => { if (en.isIntersecting) { o.disconnect(); run(); } }, { rootMargin: margin });
      o.observe(el);
    };
    once($('#hcw'), '400px', () => { wxNear = true; renderWeatherCard(); });
    once(fl, '400px', () => { flight.seen = true; flight.sprite(); });

    const sendSec = $('#send');
    if (sendSec) {
      const o = new IntersectionObserver(([en]) => {
        if (!en.isIntersecting) return;
        o.disconnect();
        if (!reduce.matches) setTimeout(() => { if (!sentOnce) send('miss'); }, 900);
      }, { threshold: 0.4 });
      o.observe(sendSec);
    }
  } else {
    $$('.rv').forEach((el) => el.classList.add('in'));
  }

  document.addEventListener('visibilitychange', () => { if (!document.hidden) { tick(true); flight.kick(); } });
  const onReduce = () => { flight.draw(); flight.kick(); };
  if (reduce.addEventListener) reduce.addEventListener('change', onReduce);

  // home card
  const hcw = $('#hcw');
  $$('.pg button').forEach((b) => b.addEventListener('click', () => {
    hcw.dataset.card = b.dataset.card;
    $$('.pg button').forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
  }));

  // theme
  const themeButtons = $$('[data-set-theme]');
  const syncTheme = () => {
    themeButtons.forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.setTheme === root.dataset.theme)));
    flight.sprite();
    loadGlobe();
    tick(true);
  };
  themeButtons.forEach((b) => b.addEventListener('click', () => {
    if (b.dataset.setTheme === root.dataset.theme) return;
    // 두 테마는 섹션 높이가 달라서, 보고 있던 섹션 안의 같은 비율 위치로 맞춰요
    const line = 60;
    const at = $$('main > section').find((s) => s.getBoundingClientRect().bottom > line);
    const box = at && at.getBoundingClientRect();
    const ratio = box ? (line - box.top) / box.height : 0;
    const keep = window.scrollY > 8 && at;
    window.ojakgyoTheme(b.dataset.setTheme, true);
    syncTheme();
    if (keep) {
      const now = at.getBoundingClientRect();
      window.scrollTo({ top: window.scrollY + now.top + ratio * now.height - line, behavior: 'instant' });
    }
  }));

  syncTheme();
  renderCity();
  setInterval(() => tick(false), 1000);
})();
