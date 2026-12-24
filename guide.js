// The upgrade guide in the Upgrades tab: a draft to try with the game's own numbers (data/guide.json, written by game/make_site.py).
function setupGuide(D) {
  const $ = (id) => document.getElementById(id);
  const upgrades = D.augs;                                   // [key, name, what it does, most]
  const indexOf = Object.fromEntries(upgrades.map((a, i) => [a[0], i]));
  const cap = (s) => s[0].toUpperCase() + s.slice(1);
  const card = (title, body, small = '') => `<article class="card guide-card"><h3>${escapeHtml(title)}</h3>${small ? `<p class="card-kicker">${escapeHtml(small)}</p>` : ''}<p>${body}</p></article>`;
  const levels = (rows) => rows.map(([level, text]) => `<strong>Level ${level}:</strong> ${escapeHtml(text)}`).join('<br>');

  $('guide-more').innerHTML = D.more.map((m) => card(m[0], levels(m[1]))).join('');
  $('guide-sources').innerHTML = D.sources.map((s) => card(s[0], escapeHtml(s[1]))).join('');
  $('guide-synergies').innerHTML = D.syns.map((s) => card(s[0], escapeHtml(`${cap(s[3])}.`), `${upgrades[indexOf[s[1]]][1]} + ${upgrades[indexOf[s[2]]][1]}`)).join('');
  $('guide-weapon').innerHTML = D.weps.map((w, i) => `<option value="${i}">${escapeHtml(w.name)}</option>`).join('');

  // A card: 'tune' (a weapon level), a number (an upgrade), 'w3' (a weapon) or 'a2' (an ability).
  const fresh = () => ({ weapon: 4, level: 0, ore: 0, gas: 0, rolls: 0, has: { dmg: 1 }, own: ['w4'], offer: ['tune', indexOf.crit, 'w1'] });
  let S = fresh();
  let history = [];
  const count = (key) => S.has[key] || 0;
  const pick = (list) => list[Math.floor(Math.random() * list.length)];
  const luck = (percent) => Math.random() * 100 < percent;

  function deal() {
    const open = upgrades.map((_, i) => i).filter((i) => count(upgrades[i][0]) < upgrades[i][3]);
    const begun = open.filter((i) => count(upgrades[i][0]) > 0);
    const fresh_ = [...D.weps.map((_, i) => `w${i}`), ...D.abils.map((_, i) => `a${i}`)].filter((c) => !S.own.includes(c));
    const hasAbility = S.own.some((c) => c[0] === 'a');
    const offer = [S.level < D.top && (!begun.length || luck(D.chance.tune)) ? 'tune' : pick(begun.length ? begun : open)];
    const another = () => { const left = open.filter((i) => !offer.includes(i)); if (left.length) offer.push(pick(left)); };
    another();
    if (!hasAbility && luck(D.chance.first)) offer.push(pick(fresh_.filter((c) => c[0] === 'a')));
    else if (hasAbility && fresh_.length && luck(D.chance.new)) offer.push(pick(fresh_));
    else another();
    S.offer = offer;
  }

  function face(c) {
    const weapon = D.weps[S.weapon];
    const next = D.levels.findIndex((l) => l > S.level);
    if (c === 'tune') return ['weapon', `Weapon level ${S.level + 1}`, `+${D.up}% damage with every weapon`, next < 0 ? 'All effects are open' : `Level ${D.levels[next]}: ${weapon.fx[next][0]}, ${weapon.fx[next][1]}`];
    if (c[0] === 'w') return ['weapon', D.weps[+c.slice(1)].name, D.weps[+c.slice(1)].says, 'New weapon'];
    if (c[0] === 'a') return ['field', D.abils[+c.slice(1)].name, `${D.abils[+c.slice(1)].says}.`, 'New ability'];
    return ['survival', upgrades[c][1], cap(upgrades[c][2]), `You have ${count(upgrades[c][0])} of ${upgrades[c][3]}`];
  }

  function draw() {
    const weapon = D.weps[S.weapon];
    const plain = weapon.base / 10 * 24 / weapon.cd;
    const gain = (1 + D.up / 100 * S.level) * (1 + 0.15 * count('dmg')) * (1 + 0.1 * count('rate'));
    const opened = D.levels.filter((l) => S.level >= l).length;
    $('guide-weapon').value = S.weapon;
    $('guide-dps').textContent = (plain * gain).toFixed(1);
    $('guide-gain').textContent = `+${Math.round((gain - 1) * 100)}%`;
    $('guide-level').textContent = S.level;
    $('guide-paid').textContent = `${S.ore} / ${S.gas}`;
    $('guide-fill').style.width = `${Math.min(100, gain / 8 * 100)}%`;
    $('guide-effects').textContent = (opened ? `Effects open: ${weapon.fx.slice(0, opened).map((f) => f[0]).join(', ')}. ` : '')
      + (opened < 3 ? `Next at level ${D.levels[opened]}: ${weapon.fx[opened][0]}, ${weapon.fx[opened][1]}.` : 'That is all of them.');
    $('guide-roll').textContent = `Three others: ${D.reroll[0] * (S.rolls + 1)} minerals, ${D.reroll[1] * (S.rolls + 1)} gas`;
    $('guide-undo').disabled = !history.length;
    $('guide-cards').innerHTML = S.offer.map((c, i) => {
      const [kind, name, says, small] = face(c);
      return `<button type="button" class="draft-pick ${kind}" data-card="${i}"><span class="draft-pick-tag">${escapeHtml(small)}</span><strong>${escapeHtml(name)}</strong><p>${escapeHtml(says)}</p></button>`;
    }).join('');
    const kept = Object.keys(S.has).map((k) => `${upgrades[indexOf[k]][1]} ×${S.has[k]}`).concat(S.own.filter((c) => c[0] === 'a').map((c) => D.abils[+c.slice(1)].name));
    const pairs = D.syns.filter((s) => count(s[1]) > 1 && count(s[2]) > 1).map((s) => s[0]);
    $('guide-kept').textContent = `Kept: ${kept.join(', ') || 'nothing yet'}${pairs.length ? `. Synergy open: ${pairs.join(', ')}` : ''}`;
  }

  const act = (change) => { history.push(JSON.stringify(S)); change(); draw(); };

  $('guide-cards').addEventListener('click', (event) => {
    const button = event.target.closest('button');
    if (!button) return;
    act(() => {
      const c = S.offer[button.dataset.card];
      if (c === 'tune') S.level += 1;
      else if (typeof c === 'number') S.has[upgrades[c][0]] = count(upgrades[c][0]) + 1;
      else { S.own.push(c); if (c[0] === 'w') S.weapon = +c.slice(1); }
      S.rolls = 0;
      deal();
    });
  });
  $('guide-roll').addEventListener('click', () => act(() => { S.rolls += 1; S.ore += D.reroll[0] * S.rolls; S.gas += D.reroll[1] * S.rolls; deal(); }));
  $('guide-undo').addEventListener('click', () => { if (history.length) { S = JSON.parse(history.pop()); draw(); } });
  $('guide-reset').addEventListener('click', () => act(() => { S = fresh(); }));
  $('guide-weapon').addEventListener('change', (event) => {
    const i = +event.target.value;
    act(() => { S.weapon = i; if (!S.own.includes(`w${i}`)) S.own.push(`w${i}`); });
  });
  draw();
}
