/* Today Outside: a card for sensor.today_outside. Made with Claude (Anthropic) for the SEA Neighborhood page. */
const ENTITY = 'sensor.today_outside';
const FLASH_PAGE = 'https://aty.sdsu.edu/observing/advice.html';
const COLORS = ['var(--divider-color)', '#e3a32b', '#2e9e6b'];
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
// A whale's tail, as the icons have no whale.
const TAIL = '<svg viewBox="0 0 24 24"><path fill="currentColor" d="M12 9.2C10.6 6.2 6.6 4.4 1.8 5c1.2 4.3 4.3 6.6 8 6.7.5 2.900.200 5.600-1.300 8.300h7c-1.500-2.700-1.800-5.400-1.300-8.300 3.700-.100 6.800-2.400 8-6.700-4.800-.600-8.800 1.200-10.200 4.200z"/></svg>';
const STYLE = `
  :host { display: block; }
  ha-card { padding: 14px 16px 10px; container-type: inline-size; }
  :host([bare]) ha-card { background: none; border: none; box-shadow: none; padding: 0 12px 8px; }
  h2 { font-size: 18px; font-weight: 500; line-height: 1.3; margin: 0 0 6px; color: var(--primary-text-color); }
  .rows { display: grid; grid-template-columns: 1fr; }
  .cell { min-width: 0; }
  .row { all: unset; box-sizing: border-box; width: 100%; display: flex; align-items: flex-start; gap: 14px; padding: 8px 4px; border-radius: 10px; }
  button.row { cursor: pointer; -webkit-tap-highlight-color: transparent; }
  button.row:focus-visible { outline: 2px solid var(--primary-color); }
  .icon { flex: none; width: 24px; height: 24px; margin-top: 4px; color: var(--state-icon-color, #44739e); }
  .icon ha-icon, .icon svg { width: 24px; height: 24px; --mdc-icon-size: 24px; display: block; }
  .text { flex: 1; min-width: 0; }
  .top { display: flex; justify-content: space-between; gap: 10px; font-size: 14px; line-height: 1.4; color: var(--primary-text-color); }
  .top > span { min-width: 0; text-wrap: balance; }
  .top b { font-weight: 500; text-align: right; flex: none; }
  .sub { font-size: 12px; line-height: 1.4; color: var(--secondary-text-color); margin-top: 1px; }
  .no { color: #b3541e; } .yes { color: #1d7a50; }
  :host([dark]) .no { color: #f0935c; } :host([dark]) .yes { color: #5fcf9a; }
  .chev { display: inline-block; width: 6px; height: 6px; border: solid var(--secondary-text-color); border-width: 0 1.5px 1.5px 0; transform: rotate(45deg) translate(-2px, -2px); margin-left: 7px; opacity: 0.8; }
  [aria-expanded=true] .chev { transform: rotate(225deg) translate(-2px, -2px); }
  .bar { position: relative; height: 9px; border-radius: 5px; overflow: hidden; background: ${COLORS[0]}; flex: 1; }
  .bar i { position: absolute; top: 0; bottom: 0; }
  .bar u { position: absolute; top: 0; bottom: 0; width: 2px; background: var(--primary-text-color); }
  .strip { margin: 7px 0 2px; }
  .hours { display: flex; justify-content: space-between; font-size: 11px; color: var(--secondary-text-color); margin-top: 2px; }
  .more { font-size: 13px; line-height: 1.5; color: var(--primary-text-color); padding: 4px 4px 10px 42px; }
  .more p { margin: 8px 0 0; color: var(--secondary-text-color); font-size: 12px; }
  .more a { color: var(--primary-color); text-decoration: none; }
  .week { display: flex; align-items: center; gap: 10px; margin: 6px 0; }
  .week span { width: 34px; } .week .bar { height: 12px; }
  .key { display: flex; flex-wrap: wrap; gap: 4px 14px; font-size: 12px; margin-top: 8px; }
  .key i { display: inline-block; width: 10px; height: 10px; border-radius: 3px; margin-right: 6px; }
  .check { display: flex; align-items: center; gap: 9px; margin: 4px 0; }
  .check ha-icon { --mdc-icon-size: 18px; width: 18px; height: 18px; flex: none; } .check span { flex: 1; } .check em { font-style: normal; color: var(--secondary-text-color); font-size: 12px; }
  .wide { display: none; }
  @container (min-width: 760px) {
    .rows { grid-template-columns: repeat(3, 1fr); gap: 4px 18px; }
    .row { gap: 10px; }
    .cell .more { display: none; }
    .wide { display: block; } .wide .more { max-width: 560px; padding-left: 38px; }
    .top { flex-direction: column; gap: 0; } .top b { text-align: left; font-size: 16px; }
  }
  /* One row where all five fit, as on a desktop. */
  @container (min-width: 1280px) { .rows { grid-template-columns: repeat(5, 1fr); } }
`;

class TodayOutsideCard extends HTMLElement {
  setConfig(config) {
    this._config = { ...config };
    if (this.shadowRoot) { this._last = null; this._draw(); return; }
    this.attachShadow({ mode: 'open' });
    this.shadowRoot.innerHTML = `<style>${STYLE}</style><ha-card><div id="body"></div></ha-card>`;
    this._body = this.shadowRoot.getElementById('body');
    this._body.addEventListener('click', (event) => {
      const row = event.target.closest('button.row');
      if (row) { this._open = this._open === row.dataset.key ? null : row.dataset.key; this._draw(true); this._body.querySelector(`button.row[data-key=${row.dataset.key}]`)?.focus({ preventScroll: true }); }
    });
  }

  set hass(hass) {
    this._hass = hass;
    this.toggleAttribute('dark', Boolean(hass?.themes?.darkMode));
    this._draw();
  }

  connectedCallback() { this._timer = setInterval(() => this._draw(true), 60000); }

  disconnectedCallback() { clearInterval(this._timer); }

  static getStubConfig() { return {}; }

  getCardSize() { return 4; }

  _format(options) {
    return (s) => new Intl.DateTimeFormat(this._hass?.locale?.language || undefined, { timeZone: this._hass?.config?.time_zone, ...options }).format(new Date(s * 1000));
  }

  // "Noon", "4 PM", "3:30 PM".
  _time(s) {
    const [h, m] = this._format({ hour: '2-digit', minute: '2-digit', hourCycle: 'h23' })(s).split(':').map(Number);
    if (h === 12 && !m) return 'Noon';
    return this._format(m ? { hour: 'numeric', minute: '2-digit' } : { hour: 'numeric' })(s);
  }

  _span([a, b]) {
    const [x, y] = [this._time(a), this._time(b)];
    const half = y.slice(-3);
    return `${/ [AP]M$/.test(x) && x.endsWith(half) ? x.slice(0, -3) : x}–${y}`;
  }

  _dayName(s, now) {
    const day = this._format({ year: 'numeric', month: 'numeric', day: 'numeric' });
    if (day(s) === day(now)) return 'today';
    if (day(s) === day(now + 86400)) return 'tomorrow';
    return this._format({ weekday: 'long' })(s);
  }

  _bar(d, now) {
    let s = '';
    const n = d.open.length;
    for (let i = 0; i < n;) {
      let j = i;
      while (j < n && d.open[j] === d.open[i]) j += 1;
      if (d.open[i] !== '0') s += `<i style="left:${(i / n) * 100}%;width:${((j - i) / n) * 100}%;background:${COLORS[d.open[i]]}"></i>`;
      i = j;
    }
    const x = (now - d.start) / (n * 900);
    return `<div class="bar">${s}${x > 0 && x < 1 ? `<u style="left:${x * 100}%"></u>` : ''}</div>`;
  }

  _hours(d) {
    const end = d.start + d.open.length * 900;
    return `<div class="hours"><span>${this._time(d.start)}</span><span>${this._time(end)}</span></div>`;
  }

  // What to say about the walk on the day shown.
  _walk(a, now) {
    const d = a.walk;
    if (!d) return { value: '–', sub: 'No wave forecast now' };
    const left = (list) => list.filter((w) => w[1] - 1800 > now);
    const [likely] = left(d.likely);
    const [maybe] = left(d.maybe);
    if (likely) {
      const back = likely[1] - 3600;
      const open = likely[0] <= now;
      return { value: open ? `Until ${this._time(likely[1])}` : this._span(likely), kind: 'yes', sub: `${open ? 'Likely open now' : 'Likely open'}. ${back > now ? `Turn back by ${this._time(back)}` : 'Closing soon'}`, strip: true };
    }
    if (maybe) return { value: 'Maybe', sub: `${maybe[0] <= now ? `Until ${this._time(maybe[1])}` : this._span(maybe)}, with care`, strip: true };
    const next = a.week.slice(1).find((w) => w.likely.length);
    const try2 = next ? null : a.week.slice(1).find((w) => w.maybe.length);
    const over = d.maybe.length ? 'Closed for the day. ' : '';
    const say = (w, list) => `${this._dayName(w.start, now)}, ${this._span(list.reduce((p, q) => (q[1] - q[0] > p[1] - p[0] ? q : p)))}`;
    return { value: 'Blocked', kind: 'no', sub: over + (next ? `Next likely ${say(next, next.likely)}` : try2 ? `Next maybe ${say(try2, try2.maybe)}` : a.week.length > 1 ? `Through ${this._dayName(a.week.at(-1).start, now)} at least` : '') };
  }

  // "High surf advisory to Saturday, 4 PM".
  _alertSays({ name, end }, now) {
    const day = this._dayName(end, now);
    return `${name} to ${day === 'today' ? '' : `${day}, `}${this._time(end)}`;
  }

  _walkMore(a, now) {
    const rows = a.week.map((d) => `<div class="week"><span>${esc(this._format({ weekday: 'short' })(d.start))}</span>${this._bar(d, now)}</div>`).join('');
    return `${rows}${a.week.length ? `<div style="margin-left:44px">${this._hours(a.week[0])}</div>` : ''}
      <div class="key">${['Blocked', 'Maybe', 'Likely open'].map((w, i) => `<span><i style="background:${COLORS[i]}"></i>${w}</span>`).reverse().join('')}</div>
      <p>From the beach at the foot of Sumner Canyon, south to Scripps Pier, past the rocky points south of the Mushroom House. This is an estimate from the tide, the sea level and the waves. It does not know how much sand there is, so look before you go, watch for bigger sets, and leave time to come back. Stay clear of the cliffs.</p>`;
  }

  // Whether the wind suits the Torrey Pines Gliderport on the day shown.
  _glide(a, now) {
    const d = a.glide?.[0];
    if (!d) return { value: '–', sub: 'No wind forecast now' };
    if (now > d.start + d.open.length * 900 - 1800) return { value: 'Over for today', sub: this._glideNext(a, now) };
    const left = (list) => list.filter((w) => w[1] - 1800 > now);
    const [likely] = left(d.likely);
    const [maybe] = left(d.maybe);
    const one = likely || maybe;
    if (one) return { value: likely ? 'Likely' : 'Maybe', kind: likely ? 'yes' : '', sub: `${one[0] <= now ? `Until ${this._time(one[1])}` : this._span(one)}${d.wind ? `, ${d.wind}` : ''}`, strip: d };
    return { value: 'Unlikely', sub: [d.against && `${d.against}.`, this._glideNext(a, now)].filter(Boolean).join(' ') };
  }

  _glideNext(a, now) {
    const later = a.glide.slice(1);
    const next = later.find((w) => w.likely.length) || later.find((w) => w.maybe.length);
    return next ? `${next.likely.length ? 'Likely' : 'Maybe'} ${this._dayName(next.start, now)}.` : '';
  }

  // Gray whales: whether the sea lets them be seen.
  _spouts(a) {
    const s = a.spouts;
    const day = a.tomorrow ? 'tomorrow' : 'today';
    if (!s) return '';
    if (s.sea === 'rough') return `Seas too rough to spot them ${day}`;
    if (s.sea === 'chop') return `Some chop, harder to spot ${day}`;
    return s.all ? `Calm sea, good spotting ${day}` : `Best spotting ${this._span([s.from, s.to])}, calm sea`;
  }

  _glideMore(a, now) {
    const rows = a.glide.map((d) => `<div class="week"><span>${esc(this._format({ weekday: 'short' })(d.start))}</span>${this._bar(d, now)}</div>`).join('');
    return `${rows}<div style="margin-left:44px">${this._hours(a.glide[0])}</div>
      <div class="key">${['Unlikely', 'Maybe', 'Likely'].map((w, i) => `<span><i style="background:${COLORS[i]}"></i>${w}</span>`).reverse().join('')}</div>
      <p>Paragliders and hang gliders ride the wind that rises over the cliffs at the Torrey Pines Gliderport, just north of here. They need a steady wind off the ocean, 7 to 20 mph from about due west, and no rain. This is an estimate from the wind forecast, which does not know the lift at the cliff. Watch from the gliderport, or look up from the beach.</p>
      <p><a href="https://www.flytorrey.com/" target="_blank" rel="noopener noreferrer">Torrey Pines Gliderport ›</a></p>`;
  }

  _flash(a) {
    const f = a.flash;
    if (!f) return { value: '–', sub: 'No forecast now' };
    const better = f.better && f.word !== 'Good' ? ` Better ${this._dayName(f.better, Date.now() / 1000)}.` : '';
    return { value: f.word, sub: `Sunset ${this._time(f.sunset)}, ${f.short}.${better}` };
  }

  _flashMore(a) {
    const f = a.flash;
    const icons = [['mdi:close-circle', 'var(--secondary-text-color)'], ['mdi:minus-circle', COLORS[1]], ['mdi:check-circle', COLORS[2]]];
    const checks = f ? f.checks.map(([name, ok, say]) => `<div class="check"><ha-icon icon="${icons[ok][0]}" style="color:${icons[ok][1]}"></ha-icon><span>${esc(name)}</span><em>${esc(say)}</em></div>`).join('') : '';
    return `<div>It is real. The last bit of the setting Sun turns green for a second or two. Andrew Young of San Diego State, who has studied it for decades, sees one at about <b>1 in 6</b> ocean sunsets here by eye alone, and at 5 in 6 with binoculars.</div>
      <div style="margin-top:8px">${checks}</div>
      ${f ? `<div style="margin-top:6px">From the beach: <b>${f.beach.toLowerCase()}</b>. From the bluff: <b>${f.bluff.toLowerCase()}</b>.</div>` : ''}
      <p>Sit low by the water when the sea is warmer than the air, as in winter. The bluff is better when warm air lies on cool, as in spring and in Santa Ana weather. Look only as the last edge of the Sun goes under. Looking sooner can harm your eyes, and much more so through binoculars.</p>
      <p><a href="${FLASH_PAGE}" target="_blank" rel="noopener noreferrer">How to see one, by Andrew Young, SDSU ›</a></p>`;
  }

  _wildlife(a, now) {
    const { here, grunion } = a.wildlife;
    const night = grunion[0];
    const run = night && this._dayName(night[0], now);
    if (night && (run === 'today' || (a.tomorrow && run === 'tomorrow'))) {
      return { icon: 'mdi:fish', value: run === 'today' ? 'Grunion tonight' : 'Grunion tomorrow', sub: night[1] ? `Likely from ${this._time(night[1])}, for two hours` : 'After the high tide' };
    }
    const order = ['sharks', 'gray', 'blue', 'grunion', 'lions', 'seals'];
    const one = [...here].sort((p, q) => order.indexOf(p.key) - order.indexOf(q.key))[0];
    if (!one) return null;
    const icon = { sharks: 'mdi:shark', grunion: 'mdi:fish', seals: 'mdi:paw', lions: 'mdi:paw' }[one.key];
    const next = one.key === 'gray' && a.spouts ? this._spouts(a) : one.key === 'grunion' && night ? `Next run ${this._format({ month: 'short', day: 'numeric' })(night[0])}` : one.when;
    return { icon, value: one.name, sub: next };
  }

  _wildlifeMore(a) {
    const nights = a.wildlife.grunion.map((n) => `${this._format({ weekday: 'short', month: 'short', day: 'numeric' })(n[0])}${n[1] ? `, from ${this._time(n[1])}` : ''}`);
    return a.wildlife.here.map((w) => `<div style="margin-bottom:8px"><b style="font-weight:500">${esc(w.name)}</b> <span style="color:var(--secondary-text-color)">${esc(w.when)}</span><br>${esc(w.how)}${w.key === 'grunion' && nights.length ? `<br>Likely nights: ${esc(nights.join('; '))}.` : ''}</div>`).join('');
  }

  _draw(force) {
    if (!this._body || !this._hass) return;
    const state = this._hass.states[ENTITY];
    if (!force && this._last !== undefined && state === this._last) return;
    this._last = state ?? null;
    const a = state?.attributes;
    if (!a?.wildlife) { this._body.innerHTML = '<div class="sub" style="padding:8px 4px">Starting…</div>'; return; }
    const now = Date.now() / 1000;
    const title = this._config.title ?? (a.tomorrow ? 'Tomorrow Outside' : 'Today Outside');
    const b = a.best;
    const cap = (s) => s.charAt(0).toUpperCase() + s.slice(1);
    const why = b && (b.rain >= 60 ? 'Rain likely, but least then' : b.why.length ? cap(b.why.join(', ')) : 'Much the same all day');
    const stop = a.stop || {};
    const walk = stop.walk ? { value: 'Stay off', kind: 'no', sub: this._alertSays(stop.walk, now) } : this._walk(a, now);
    const flash = this._flash(a);
    const life = this._wildlife(a, now);
    const cells = [
      { key: 'best', name: 'Best time', icon: 'mdi:weather-sunset-up', ...(stop.best ? { kind: 'no' } : {}), value: stop.best ? (a.tomorrow ? 'Not tomorrow' : 'Not today') : b ? this._span([b.from, b.to]) : '–', sub: stop.best ? stop.best : b ? why : (a.flash?.sunset ?? 0) - now > 5400 ? 'No weather forecast now' : 'Over for today' },
      { key: 'walk', name: 'Beach walk, Sumner Canyon to pier', icon: 'mdi:walk', ...walk, more: () => this._walkMore(a, now) },
      { key: 'flash', name: 'Green flash', icon: 'mdi:weather-sunset-down', ...flash, more: () => this._flashMore(a) },
      { key: 'glide', name: 'Gliders at Torrey Pines', icon: 'mdi:paragliding', ...this._glide(a, now), more: () => this._glideMore(a, now) },
      ...(life ? [{ key: 'life', name: 'In season', ...life, more: () => this._wildlifeMore(a) }] : []),
    ];
    const html = cells.map((c) => {
      const open = this._open === c.key;
      const inside = `<span class="icon">${c.icon ? `<ha-icon icon="${c.icon}"></ha-icon>` : TAIL}</span><span class="text"><span class="top"><span>${esc(c.name)}${c.more ? '<span class="chev"></span>' : ''}</span><b class="${c.kind || ''}">${esc(c.value)}</b></span><span class="sub" style="display:block">${esc(c.sub)}</span>${c.strip ? `<span class="strip" style="display:block">${this._bar(c.strip === true ? a.walk : c.strip, now)}${this._hours(c.strip === true ? a.walk : c.strip)}</span>` : ''}</span>`;
      return `<div class="cell">${c.more ? `<button class="row" data-key="${c.key}" aria-expanded="${open}">${inside}</button>` : `<div class="row">${inside}</div>`}${open ? `<div class="more">${c.more()}</div>` : ''}</div>`;
    }).join('');
    const opened = cells.find((c) => c.key === this._open);
    this._body.innerHTML = `${title ? `<h2>${esc(title)}</h2>` : ''}<div class="rows">${html}</div>${opened?.more ? `<div class="wide"><div class="more">${opened.more()}</div></div>` : ''}`;
  }
}

if (!customElements.get('today-outside-card')) {
  customElements.define('today-outside-card', TodayOutsideCard);
  (window.customCards ??= []).push({ type: 'today-outside-card', name: 'Today Outside', description: 'Best time, beach walk, green flash and wildlife.' });
}

/* The banner of the neighborhood page. A photo on ordinary days; its own picture when something special is near. */
const HERE = '/today_outside_static/';
const VERSION = '1.7.0';
const SCENES = {
  // Phones show the print. The longer banner has a set of waves made from it, the last of them his.
  waves: { top: '#143560', phone: 'waves-phone', credit: '<span class="wide">After </span>Hokusai, c. 1831' },
  // Black ink on cream paper, so the words are dark. Phones have their own arrangement.
  grunion: { ink: true, top: '#fdf6ea', phone: 'grunion-phone' },
  // Days of the year. `plain` pictures leave room for the words themselves, so nothing is laid over them.
  keeling: { plain: true, top: '#1a2438', phone: 'keeling-phone', say: 'The Keeling Curve began this day in 1958', credit: '<span class="wide">CO₂ at Mauna Loa, 1958 to 2026. Data: Scripps, NOAA. </span>Photo: NOAA Corps' },
  sharks: { plain: true, ink: true, top: '#b9d0bd', phone: 'sharks-phone', say: 'Leopard shark season in La Jolla', credit: '<i>Triakis semifasciata</i>' },
  ellen: { plain: true, ink: true, top: '#f3dfc0', phone: 'ellen-phone', say: 'Ellen Browning Scripps, born this day in 1836', credit: 'Dedicated to preserving the Torrey pine <br class="small">and other native plants' },
  revelle: { plain: true, top: '#0f253e', phone: 'revelle-phone', source: 'https://www.flickr.com/photos/noaaphotolib/5142792691/', say: 'Roger Revelle, born this day in 1909', credit: '<span class="wide">His namesake ship off Antarctica. </span>Photo: NOAA<span class="wide"> Photo Library</span>, CC BY 2.0<span class="wide">, cropped</span>' },
  // The lowest daytime tides of the year.
  lowtide: { plain: true, top: '#22395a', phone: 'lowtide-phone', credit: 'Photo: FortranFour' },
  // The evenings when the sun sets in line with Scripps Pier, and the days before.
  henge: { plain: true, top: '#09181e', phone: 'henge-phone', credit: 'Photo: Dan Kinney' },
  // The evenings when the sun sets at the end of the Salk Institute's courtyard, and the days before.
  salk: { plain: true, top: '#05011f', phone: 'salk-phone', source: 'https://www.flickr.com/photos/ajax8055/7003234313/', credit: 'Photo: Andy Kennelly, CC BY-NC 2.0<span class="wide">, cropped</span>' },
  munk: { plain: true, ink: true, top: '#cfdfd6', phone: 'munk-phone', say: 'Walter Munk, born this day in 1917', credit: 'Waves Across the Pacific, 1963' },
};
const BANNER_STYLE = `
  :host { display: block; container-type: inline-size; }
  a { all: unset; box-sizing: border-box; cursor: pointer; position: relative; display: block; overflow: hidden; height: clamp(150px, 20vw, 210px); padding: 16px 20px; border-radius: 16px; color: #fff; box-shadow: 0 2px 8px rgba(0,0,0,0.25); -webkit-tap-highlight-color: transparent; }
  a:focus-visible { outline: 3px solid var(--primary-color); outline-offset: 2px; }
  .title { width: fit-content; cursor: default; user-select: none; -webkit-user-select: none; touch-action: manipulation; font-size: clamp(24px, 3.4vw, 36px); line-height: 1.15; font-weight: 700; text-shadow: 0 1px 4px rgba(0,0,0,0.65); }
  .say { font-size: 16px; line-height: 1.3; font-weight: 600; margin-top: 6px; text-shadow: 0 1px 4px rgba(0,0,0,0.85); }
  .when { font-size: 14px; line-height: 18px; font-weight: 500; margin-top: 7px; text-shadow: 0 1px 4px rgba(0,0,0,0.85); }
  /* A little smaller than the date. A long name takes a second line rather than run into the button. */
  .holiday { font-size: 12.5px; line-height: 16px; font-weight: 600; text-shadow: 0 1px 4px rgba(0,0,0,0.85); }
  .say + .holiday { margin-top: 7px; }
  .holiday + .when { margin-top: 0; }
  .date .holiday { white-space: normal; text-wrap: balance; max-width: calc(100cqw - 232px); margin-left: auto; }
  .open { position: absolute; left: 20px; bottom: 16px; padding: 6px 15px; border-radius: 18px; border: 1px solid rgba(255,255,255,0.75); background: rgba(6,20,36,0.18); font-size: 14px; line-height: 20px; font-weight: 600; text-shadow: 0 1px 4px rgba(0,0,0,0.75); }
  /* The tint behind the words is printed over the picture, like another block of blue. */
  .special:not(.ink) { background-blend-mode: multiply, normal; }
  .special .open { background: rgba(20,41,74,0.55); }
  .special .credit { color: #14294a; opacity: 1; font-weight: 700; text-shadow: 0 0 3px #f6eedc, 0 0 3px #f6eedc, 0 0 6px #f6eedc; }
  .date { position: absolute; right: 20px; bottom: 8px; text-align: right; white-space: nowrap; font-size: 14px; line-height: 18px; font-weight: 600; text-shadow: 0 1px 4px rgba(0,0,0,0.65); }
  .credit { font-size: 9px; line-height: 12px; margin-top: 3px; opacity: 0.9; text-shadow: 0 1px 4px rgba(0,0,0,0.9); }
  .special.plain { background-blend-mode: normal; }
  .credit .small { display: none; }
  .plain.ink .credit { color: #1d1b19; text-shadow: none; }
  .plain:not(.ink) .credit { color: #fff; text-shadow: 0 1px 3px rgba(0,0,0,0.9); }
  .ink { color: #1d1b19; }
  .ink .title, .ink .say, .ink .when, .ink .holiday, .ink .open { text-shadow: none; }
  .ink .open { border-color: rgba(29,27,25,0.7); background: rgba(253,246,234,0.7); }
  @container (min-width: 600px) and (max-width: 860px) { .special.plain.ink { background-position: right -90px center !important; } }
  @container (max-width: 599px) {
    .special { background: linear-gradient(to bottom, #42659a 0%, #5f80ae 40%, #fff 68%, #fff 100%), var(--phone) center 38% / cover no-repeat var(--top) !important; }
    .special .say { font-size: 14px; margin-top: 3px; }
    .special .when { font-size: 13px; line-height: 16px; margin-top: 2px; }
    .special .holiday + .when, .special .wide { display: none; }
    .say + .holiday { margin-top: 2px; }
    .special.ink { background: var(--phone) right center / auto 100% no-repeat var(--top) !important; }
    .credit .small { display: inline; }
    .special.plain { background: var(--phone) right center / cover no-repeat var(--top) !important; }
  }
  /* The smallest phones: room between the button and the date. */
  @container (max-width: 364px) {
    .open { left: 16px; padding: 6px 11px; font-size: 13px; }
    .date { right: 16px; font-size: 13px; }
    .date .holiday { font-size: 12px; max-width: calc(100cqw - 200px); }
  }
`;

class SeaBannerCard extends HTMLElement {
  setConfig(config) {
    this._config = { ...config };
    if (!this.shadowRoot) this.attachShadow({ mode: 'open' });
    this._key = null;
    this._draw();
  }

  set hass(hass) { this._hass = hass; this._draw(); }

  connectedCallback() { this._timer = setInterval(() => this._draw(), 60000); }

  disconnectedCallback() { clearInterval(this._timer); clearTimeout(this._next); this._show = null; }

  static getStubConfig() { return { title: 'Banner', photo: '' }; }

  getCardSize() { return 4; }

  getGridOptions() { return { columns: 'full' }; }

  _format(options, s) {
    return new Intl.DateTimeFormat('en-US', { timeZone: this._hass.config?.time_zone, ...options }).format(s ? new Date(s * 1000) : new Date());
  }

  _say(b) {
    if (SCENES[b.kind].say) return SCENES[b.kind].say;
    const time = () => this._format({ hour: 'numeric', minute: '2-digit' }, b.at);
    if (b.kind === 'henge') return `Scrippshenge ${b.tonight ? 'tonight' : b.days}, sunset ${time()}`;
    if (b.kind === 'salk') return `Salkhenge ${b.tonight ? 'tonight' : b.days}, sunset ${time()}`;
    if (b.kind === 'lowtide') return `Very low tide today, −${Math.abs(b.feet).toFixed(1)} ft at ${time()}`;
    if (b.kind === 'grunion') return b.at ? `Grunion tonight, from ${time()}` : 'Grunion tonight, after the high tide';
    const day = (s) => this._format({ year: 'numeric', month: 'numeric', day: 'numeric' }, s);
    const now = Date.now() / 1000;
    const when = b.at <= now || day(b.at) === day(now) ? 'today' : this._format({ weekday: 'long' }, b.at);
    return `Big waves ${when}, near ${Math.round(b.feet)} ft`;
  }

  // Five quick taps on the title show the other banners in turn, then the usual one again. One more tap ends it.
  _tap(event) {
    event.preventDefault();
    event.stopPropagation();
    if (this._show) { this._end(); return; }
    const now = Date.now();
    this._taps = [...(this._taps || []).filter((t) => now - t < 2500), now];
    if (this._taps.length >= 5) { this._taps = []; this._tour(); }
  }

  async _tour() {
    const usual = this._kind || 'photo';
    const list = [...Object.keys(SCENES), 'photo'].filter((k) => k !== usual);
    const files = list.flatMap((k) => (SCENES[k] ? [k, SCENES[k].phone].filter(Boolean) : []));
    this._show = usual;
    // The pictures first, so that none comes up blank, but no longer than three seconds.
    await Promise.race([Promise.all(files.map((f) => { const i = new Image(); i.src = `${HERE}${f}.jpg?v=${VERSION}`; return i.decode().catch(() => {}); })), new Promise((done) => { setTimeout(done, 3000); })]);
    if (!this._show || !this.isConnected) return;
    const step = () => {
      const kind = list.shift();
      if (!kind) { this._end(); return; }
      this._show = kind;
      this._draw();
      this._next = setTimeout(step, 5000);
    };
    step();
  }

  _end() {
    clearTimeout(this._next);
    this._show = null;
    this._draw();
  }

  _draw() {
    if (!this._hass || !this.shadowRoot) return;
    const c = this._config;
    const a = this._hass.states[c.entity || ENTITY]?.attributes || {};
    const real = c.preview || (SCENES[a.banner?.kind] ? a.banner : null);
    this._kind = real?.kind;
    const tour = this._show && this._show !== (this._kind || 'photo');
    const b = tour ? (SCENES[this._show] ? { kind: this._show } : null) : real;
    const p = Object.fromEntries(new Intl.DateTimeFormat('en-US', { timeZone: this._hass.config?.time_zone, weekday: 'short', month: 'short', day: 'numeric', year: 'numeric' }).formatToParts(new Date()).map((x) => [x.type, x.value]));
    const date = `${p.weekday} • ${p.month} ${p.day} • ${p.year}`;
    const say = b && (tour ? ({ waves: 'Preview: big waves', grunion: 'Preview: grunion night', lowtide: 'Preview: very low tide', henge: 'Preview: Scrippshenge', salk: 'Preview: Salkhenge' }[b.kind] || this._say(b)) : this._say(b));
    // The name of the holiday, when it is one, goes above the date.
    const name = c.holiday ? this._hass.states[c.holiday]?.state : '';
    const holiday = !name || ['none', 'unknown', 'unavailable'].includes(name) ? '' : `<div class="holiday">${esc(name)}</div>`;
    const key = [b?.kind, say, date, holiday].join();
    if (key === this._key) return;
    const fade = this._key !== null && this._last !== (b?.kind || 'photo');
    this._last = b?.kind || 'photo';
    this._key = key;
    const scene = b && SCENES[b.kind];
    const art = scene ? `url('${HERE}${b.kind}.jpg?v=${VERSION}')` : `url('${esc(c.photo)}')`;
    const ground = scene?.ink || scene?.plain ? `${art} right center / cover no-repeat ${scene.top}` : scene ? `linear-gradient(to right, #46699c 0%, #6585b0 24%, #fff 50%), ${art} right center / cover no-repeat ${scene.top}`
      : `linear-gradient(to bottom, rgba(6,20,36,0.6) 0%, rgba(6,20,36,0.12) 45%, rgba(6,20,36,0.12) 55%, rgba(6,20,36,0.6) 100%), ${art} center 45% / cover no-repeat #17466b`;
    this.shadowRoot.innerHTML = `<style>${BANNER_STYLE}</style><a class="${scene ? 'special' : ''} ${scene?.ink ? 'ink' : ''} ${scene?.plain ? 'plain' : ''}" href="${esc(c.url)}" target="_blank" rel="noopener noreferrer">
      <div class="title">${esc(c.title)}</div>${scene ? `<div class="say">${esc(say)}</div>${holiday}<div class="when">${date}</div>` : ''}
      <div class="open">${esc(c.button)}&nbsp; ›</div>
      <div class="date">${scene ? '' : `${holiday}${date}`}<div class="credit">${scene ? scene.credit || '' : esc(c.credit)}</div></div></a>`;
    const link = this.shadowRoot.querySelector('a');
    link.style.background = ground;
    link.querySelector('.title').addEventListener('click', (event) => this._tap(event));
    // A picture whose license asks for it: its credit opens the original.
    if (scene?.source) {
      const credit = link.querySelector('.credit');
      credit.title = 'See the original photo and its license';
      credit.addEventListener('click', (event) => { event.preventDefault(); event.stopPropagation(); window.open(scene.source, '_blank', 'noopener'); });
    }
    if (fade && !matchMedia('(prefers-reduced-motion: reduce)').matches) link.animate([{ opacity: 0.15 }, { opacity: 1 }], { duration: 500, easing: 'ease-out' });
    if (scene) { link.style.setProperty('--art', art); link.style.setProperty('--top', scene.top); if (scene.phone) link.style.setProperty('--phone', `url('${HERE}${scene.phone}.jpg?v=${VERSION}')`); }
  }
}

if (!customElements.get('sea-banner-card')) customElements.define('sea-banner-card', SeaBannerCard);
