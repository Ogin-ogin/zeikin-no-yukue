(() => {
  const D = document, root = D.documentElement, $ = s => D.querySelector(s), $$ = s => [...D.querySelectorAll(s)];
  const R = D.body.dataset.root || '';
  const keep = (k, v) => { try { localStorage.setItem(k, v) } catch {} };
  const el = (t, p = {}, ...c) => { const n = Object.assign(D.createElement(t), p); n.append(...c); return n };
  const link = (href, text) => el('a', { href, textContent: text, ...(/^https:/.test(href) && { target: '_blank', rel: 'noopener' }) });

  // 文章のくわしさ・ふりがな
  const rb = $('#rb');
  const paint = () => {
    $$('.lvl button').forEach(b => b.setAttribute('aria-pressed', b.dataset.l === root.dataset.level));
    $$('details[data-open2]').forEach(d => d.open = root.dataset.level > 1);
    rb.setAttribute('aria-pressed', root.dataset.ruby === 'on');
  };
  $$('.lvl button').forEach(b => b.onclick = () => { root.dataset.level = b.dataset.l; keep('level', b.dataset.l); paint() });
  rb.onclick = () => { root.dataset.ruby = root.dataset.ruby === 'on' ? 'off' : 'on'; keep('ruby', root.dataset.ruby); paint() };
  paint();

  // 横のメニュー(せまい画面)
  const mb = $('#mb'), sd0 = $('#side'), sc = $('#scrim');
  const menu = on => { sd0.classList.toggle('on', on); sc.hidden = !on; mb.setAttribute('aria-expanded', on); if (on) sd0.querySelector('a').focus(); else if (sd0.contains(D.activeElement)) mb.focus() };
  mb.onclick = () => menu(!sd0.classList.contains('on'));
  sc.onclick = () => menu(false);
  D.addEventListener('keydown', ev => { if (ev.key === 'Escape' && sd0.classList.contains('on')) menu(false) });
  sd0.addEventListener('focusout', ev => { if (ev.relatedTarget && !sd0.contains(ev.relatedTarget)) menu(false) });
  sd0.onclick = ev => ev.target.closest('a') && menu(false);

  // 何を知りたい? 1つえらぶと、行き先の質問が出る
  const wb = $$('.want button');
  if (wb.length) {
    const show = b => wb.forEach(x => { const on = x === b; x.setAttribute('aria-expanded', on); D.getElementById(x.getAttribute('aria-controls')).hidden = !on });
    wb.forEach(b => b.onclick = () => { const open = b.getAttribute('aria-expanded') === 'true'; show(open ? null : b); if (!open) $('#wps').scrollIntoView({ block: 'nearest', behavior: matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth' }) });
    show(null);
  }

  // 税金の使い道: 質問を1つずつ出す。# の後ろが今いる場所なので、戻るボタンでも戻れる
  const zq = $('#zq');
  if (zq) {
    const zs = $$('.zs'), go = first => { const id = location.hash.slice(1), t = zs.find(x => x.id === id) || zs[0]; zs.forEach(x => x.hidden = x !== t); if (!first || t !== zs[0]) { const h = t.querySelector('h2'); h.tabIndex = -1; h.focus({ preventScroll: true }); zq.scrollIntoView({ block: 'start' }) } };
    addEventListener('hashchange', () => go()); go(true);
    const all = $$('.zs a[href$=".html"]'); $('#omakase').onclick = ev => { ev.preventDefault(); location.href = all[Math.floor(Math.random() * all.length)].href };
  }

  // 投票日まであと何日
  const un = $('#until');
  if (un) { const n = Math.ceil((new Date(un.dataset.d + 'T00:00+09:00') - Date.now()) / 864e5); if (n >= 0) { un.textContent = n ? `あと${n}日` : '今日が投票日です'; un.hidden = false } }

  // 送る・コピー
  const flash = (b, t) => { const o = b.dataset.o ||= b.textContent; b.textContent = t; setTimeout(() => b.textContent = o, 2200) };
  const copy = async (b, t) => { try { await navigator.clipboard.writeText(t); flash(b, 'コピーしました') } catch { flash(b, 'コピーできませんでした') } };
  const share = async (b, text) => {
    const url = location.href.split('#')[0];
    if (navigator.share) { try { await navigator.share({ title: D.title, text, url }) } catch {} }
    else copy(b, `${text || D.title}\n${url}`);
  };
  $$('[data-share]').forEach(b => b.onclick = () => share(b));
  $$('[data-copy]').forEach(b => b.onclick = () => copy(b, D.getElementById(b.dataset.copy).textContent));

  // リンクで来たときに、その日の議題を開く
  const at = location.hash && D.getElementById(decodeURIComponent(location.hash.slice(1)));
  if (at?.tagName === 'DETAILS') { at.open = true; at.scrollIntoView() }

  // 議員一覧
  const gs = $('#gs');
  if (gs) {
    const gg = $('#gg'), li = $$('#gl > li');
    const gm = $('#gm');
    let lim = gm && !location.hash ? +$('#gl').dataset.n : Infinity;
    const f = () => {
      const w = gs.value.replace(/\s/g, ''); let n = 0;
      const all = w || gg.value;
      li.forEach(x => { const ok = x.dataset.s.includes(w) && (!gg.value || x.dataset.g === gg.value); n += ok; x.hidden = !ok || (!all && n > lim) });
      if (gm) gm.hidden = !!all || lim >= n;
      if ($('#g0')) $('#g0').hidden = !!n;
      $('#gc').textContent = n ? `${n}${$('#gc').dataset.u || '人'}` : '見つかりません。別の言葉をためしてください。';
    };
    gs.oninput = gg.onchange = f; f();
    if (gm) {
      gm.onclick = () => { lim += 20; f() };
      addEventListener('hashchange', () => { const t = D.getElementById(location.hash.slice(1)); if (t?.hidden) { lim = Infinity; gs.value = gg.value = ''; f(); t.scrollIntoView() } });
    }
  }

  // 資料の頼み方: えらんだ県の、さがし方
  const kk = $('#kk');
  if (kk) {
    const g = () => $('#kkm').textContent = kk.value ? `「${kk.selectedOptions[0].textContent} 情報公開 請求」でさがすと、窓口と用紙が見つかります。` : '';
    kk.addEventListener('change', g); setTimeout(g);
  }

  // 都道府県をえらぶ。前にえらんだ県を覚えておく
  const K = $$('[data-ken]'), my = (D.body.className.match(/k-(\w+)/) || [])[1];
  if (my) keep('ken', my);
  let k0 = ''; try { k0 = localStorage.getItem('ken') || '' } catch {}
  K.forEach(x => { if ([...x.options].some(o => o.value === k0)) x.value = k0; x.addEventListener('change', () => x.value && keep('ken', x.value)) });
  $$('.kf').forEach(f => f.onsubmit = ev => { ev.preventDefault(); const v = $('.kf select').value; if (v) location.href = `${R}ken/${v}.html`; else $('.kf select').focus() });

  // 地区
  const ds = $('#ds');
  if (ds) {
    const f = () => $$('.dist').forEach(x => x.hidden = x.dataset.d !== ds.value);
    ds.onchange = f; f();
  }

  // 都道府県
  const ps = $('#ps');
  if (ps) {
    const f = () => {
      $$('#pt tr.on').forEach(x => x.classList.remove('on'));
      const t = $$('#pt tbody tr').find(x => x.dataset.p === ps.value);
      if (!t) { $('#pc').textContent = ''; return }
      t.classList.add('on');
      const c = t.children;
      $('#pc').textContent = `${ps.value}は100点中${c[2].textContent.trim()}点、${c[0].textContent}位。領収書のネット公開は「${c[3].textContent}」です。`;
    };
    ps.onchange = f; f();
  }

  const yen = y => y == null ? '記載なし' : y >= 1e12 ? (y / 1e12).toFixed(1) + '兆円' : y >= 1e8 ? (y / 1e8).toLocaleString('ja', { maximumFractionDigits: y < 1e10 ? 1 : 0 }) + '億円' : y >= 1e4 ? Math.round(y / 1e4).toLocaleString() + '万円' : y.toLocaleString() + '円';
  const norm = s => s.normalize('NFKC').toLowerCase();
  const get = async u => { const r = await fetch(u); if (!r.ok) throw Error(r.status); return r.json() };
  // 言葉をふくむ文の、はじめの位置。長すぎる文は、少し手前から
  const bun = (t, i) => { const a = t.lastIndexOf('。', i) + 1; return i - a > 90 ? i - 45 : a };
  const setq = q => history.replaceState(null, '', '?q=' + encodeURIComponent(q));
  const q0 = new URLSearchParams(location.search).get('q');

  // 国の事業
  // 契約を会社の名前でさがす
  const cf = $('#cf');
  if (cf) {
    let data;
    const how = { n: '値段でくらべた', s: '値段と中身でくらべた', k: '案の良さでくらべた', b: '条件を示して相手をさがした', z: 'くらべずに相手を決めた', u: '入札で決まらず、話し合って決めた', t: '学校で使うとえらばれた教科書を、作った会社から買った' };
    cf.onsubmit = async ev => {
      ev.preventDefault();
      const w = norm($('#cq').value.trim()).split(/\s+/), st = $('#cs');
      try { data ||= await get(R + 'data/keiyaku_list.json') } catch { st.textContent = '読みこめませんでした。通信を確かめて、もう一度押してください。'; return }
      const hit = data.rows.filter(r => { const t = norm(r[0] + r[1]); return w.every(x => t.includes(x)) && (!$('#k1').checked || (r[4] === 1 && 'nskb'.includes(r[3]))) }), sum = hit.reduce((a, r) => a + r[2], 0);
      st.textContent = hit.length ? `${hit.length}件、合わせて約${yen(sum)}。${hit.length > 30 ? '金額の大きい30件を出しています。' : ''}` : '見つかりませんでした。短い言葉でためしてください。';
      $('#cl').replaceChildren(...hit.slice(0, 30).map(r => el('article', { className: 'res' }, el('h3', { textContent: `${r[0]}　${yen(r[2])}` }), el('p', { textContent: `${how[r[3]]}。${r[4] === 1 && 'nskb'.includes(r[3]) ? '手をあげたのは1社だけ。' : r[4] > 1 ? `手をあげたのは${r[4]}社。` : ''}${r[5] > 1 && r[5] <= 100 ? `上限の値段の${r[5]}%。` : ''}` }), el('p', { className: 'note', textContent: `${r[6]}「${r[1]}」` }))));
    };
  }

  const rf = $('#rf');
  if (rf) {
    let data;
    // 国の事業名では別の言い方をする言葉。どちらかに当てはまれば出す
    const TJ = JSON.parse($('#tj').textContent), LW = JSON.parse($('#lw').textContent);
    const ALT = { 奨学金: ['修学支援'], 学費: ['修学支援', '授業料'], 授業料: ['修学支援'], 最低賃金: ['賃上げ'], いじめ: ['不登校'], 通学路: ['交通安全', '歩道'] };
    const run = async () => {
      const q = $('#rq').value.trim(), st = $('#rs'), box = $('#rl'); if (!q) return;
      setq(q); st.textContent = data ? '' : '読みこんでいます。はじめの1回だけ少しかかります。';
      $('#bgo').hidden = q.includes('闇') || !/バイト|手取り|給料|税金|年収|扶養|103万|130万|178万/.test(q);
      const has = t => norm(q).split(/\s+/).every(x => [x, ...(ALT[x] || [])].some(y => t.includes(y)));
      // 「道」で「都道府県」が当たらないようにする。題に言葉がある話を先に出す
      const soto = t => norm(t).replace(/都道府県|北海道/g, '');
      const ba = q.includes('都道府県') || q.includes('北海道') ? norm : soto;
      const ea = TJ.map(t => [has(ba(t[1])) ? 0 : has(ba(t[1] + t[2])) ? 1 : q.length > 1 && has(ba(t[4])) ? 2 : 3, t]).filter(t => t[0] < 3).sort((a, b) => a[0] - b[0]).slice(0, 12).map(t => t[1]);
      $('#rt').textContent = ea.length ? `やさしい説明がある話が、${ea.length}つあります。` : 'やさしい説明がある話は、見つかりませんでした。国の書類からさがした結果を出します。';
      $('#rk').replaceChildren(...ea.map(t => el('li', {}, el('h3', {}, link(`${R}zei/${t[0]}.html`, t[1])), el('p', { textContent: `2025年度に${t[3]}。${t[2]}` }))));
      const la = LW.filter(t => has(norm(t[1] + t[2]))).slice(0, 5);
      $('#rw').replaceChildren(...(la.length ? [el('h2', { textContent: '国会で採決した話' }), el('ul', { className: 'acts' }, ...la.map(t => el('li', {}, el('h3', {}, link(`${R}kokkai/saiketsu.html#${t[0]}`, t[1])), el('p', { textContent: (t[3] ? `【${t[3]}】` : '') + t[2] }))))] : []),
        ...(ea.length ? [] : [el('p', { className: 'go' }, el('a', { className: 'btn', href: `${R}zei/index.html`, textContent: '質問に答えて、使い道をさがす' }))]));
      $('#rd').hidden = false; $('#rd').open = (!ea.length && !LW.some(t => has(norm(t[1] + t[2])))) || D.documentElement.dataset.level > 1;
      try { data ||= await get(R + 'data/rs/projects.json') } catch { st.textContent = '読みこめませんでした。通信を確かめて、もう一度押してください。'; return }
      const w = norm(q).split(/\s+/), alt = w.flatMap(x => ALT[x] || []), hit = data.rows.filter(r => { const t = norm(r[1] + r[5]); return w.every(x => [x, ...(ALT[x] || [])].some(y => t.includes(y))) });
      st.textContent = hit.length ? `${hit.length}件。使った額が大きい順です${hit.length > 30 ? '(30件まで表示)' : ''}。${alt.length ? `「${alt.join('」「')}」をふくむ事業も入れています。` : ''}` : '見つかりませんでした。短い言葉でためしてください。';
      box.replaceChildren(...hit.slice(0, 30).map(r => el('article', { className: 'res' },
        el('h3', { textContent: r[1] }), el('p', { className: 'when', textContent: `${r[2]}　2025年度に使った額 ${yen(r[3])}　2026年度の予算 ${yen(r[4])}` }),
        el('p', { textContent: r[5] + (r[5].length >= 160 ? '…' : '') }),
        ...(r[6].length ? [el('p', { className: 'note', textContent: '主な支払先: ' + r[6].slice(0, 3).map(p => `${p[0]} ${yen(p[1])}`).join('、') })] : []))));
    };
    rf.onsubmit = ev => { ev.preventDefault(); run() };
    $$('.chips button').forEach(b => b.onclick = () => { $('#rq').value = b.dataset.q; run() });
    if (q0) { $('#rq').value = q0; run() }
  }

  // 質問をさがす
  const sf = $('#sf');
  if (sf) {
    const G = JSON.parse($('#cd').textContent), box = {}; let seq = 0;
    const sd = $('#sd'), sp = $('#sp'), u0 = new URLSearchParams(location.search), d0 = u0.get('d');
    // 議会ごとのデータ。えらんだ議会の分だけ読む
    const load = p => box[p] ||= (p === 'fukuoka' ? Promise.all([get(R + 'data/questions.json'), get(R + 'data/members.json')]) : get(`${R}data/giin/${p}.json`).then(j => [j.questions, j.members]))
      .then(([q, m]) => { const at = Object.fromEntries(m.map(x => [x.id, x.district])); return q.map(x => ({ ...x, p, d: at[x.member] })) }).catch(x => { delete box[p]; throw x });
    const area = () => {
      const p = sp.value; $('#sdl').hidden = !p; $('[data-fk]').hidden = p !== 'fukuoka';
      sd.replaceChildren(el('option', { value: '', textContent: p ? G[p][0] + 'ぜんぶ' : '' }), ...(p ? G[p][1] : []).map(d => el('option', { textContent: d })));
    };
    const day = d => { const [y, m, k] = d.split('-'); return `${y}年${+m}月${+k}日` };
    const run = async () => {
      const q = $('#sq').value.trim(), d = sd.value, p = sp.value; if (!q && !d) { $('#s1').textContent = p ? '言葉を入れるか、地区をえらんでください。' : '言葉を入れてください。'; $('#l1').replaceChildren(); return }
      $('#sj').hidden = !q; $('#skn').href = `${R}kuni.html?q=${encodeURIComponent(q)}`;
      $('#sbt').hidden = q.includes('闇') || !/バイト|手取り|給料|税金|年収|扶養|103万|130万|178万/.test(q);
      const me = ++seq; history.replaceState(null, '', '?' + new URLSearchParams({ ...(q && { q }), ...(p && { p }), ...(d && { d }) })); $('#l1').replaceChildren(); $('#l2').replaceChildren();
      $('#s1').textContent = $('#s2').textContent = 'さがしています。';
      try {
        const data = (await Promise.all((p ? [p] : Object.keys(G)).map(load))).flat().sort((a, b) => a.date < b.date ? 1 : a.date > b.date ? -1 : 0);
        const hit = data.filter(x => !d || x.d === d).map(x => [x, x.items.filter(i => norm(i).includes(norm(q)))]).filter(x => x[1].length);
        if (me !== seq) return;
        $('#s1').textContent = hit.length ? `${d ? d + 'の議員、' : ''}${hit.length}件。${hit.length > 100 ? '新しい100件を出しています。' : '新しい順です。'}` : d ? `${d}の議員の質問の題名には見つかりませんでした。別の言葉か、「${G[p][0]}ぜんぶ」でためしてください。` : '質問の題名には見つかりませんでした。別の言葉をためしてください。';
        $('#l1').replaceChildren(...hit.slice(0, 100).map(([x, it]) => el('article', { className: 'res' },
          el('h3', {}, x.member ? link(`${R}${x.p === 'fukuoka' ? 'giin' : 'gikai/' + x.p}/${x.member}.html`, x.name) : x.name),
          el('p', { className: 'when' }, `${G[x.p][0]}議会 ${day(x.date)} ${x.kind}　`, link(x.url, '公式ページ')), ...it.map(i => { const [h, ...t] = i.split(/\s+(?=\d{1,2}．)/); return el('p', {}, h, ...t.flatMap(x => [el('br'), x])) }))));
      } catch { $('#s1').textContent = '読みこめませんでした。もう一度押してください。' }
      $('#l3').replaceChildren(); $('#s3').textContent = '';
      if (q && p === 'fukuoka') try {
        const k = (await get(R + 'data/kimatta.json')).items.filter(x => norm(x.title).includes(norm(q))); if (me !== seq) return;
        $('#s3').textContent = k.length ? `${k.length}件。` : '題名には見つかりませんでした。';
        $('#l3').replaceChildren(...k.map(x => el('li', {}, el('span', { className: 'when', textContent: `${day(x.date)} ${x.kind} ` }), link(x.url, x.title))));
      } catch { $('#s3').textContent = '読みこめませんでした。' }
      $('#l4').replaceChildren(); $('#s4').textContent = '';
      if (q && p === 'fukuoka') try {
        const slug = JSON.parse($('#ci').textContent), k = (await get(R + 'data/iinkai.json')).map(x => [x, x.items.filter(i => norm(i).includes(norm(q)))]).filter(x => x[1].length); if (me !== seq) return;
        $('#s4').textContent = k.length ? `${k.length}回。${k.length > 20 ? '新しい20回を出しています。' : '新しい順です。'}` : '議題には見つかりませんでした。';
        $('#l4').replaceChildren(...k.slice(0, 20).map(([x, it]) => el('li', {}, el('span', { className: 'when' }, `${day(x.date)} `, link(`${R}iinkai/${slug[x.committee]}.html#d${x.date}${x.kind === '会議' ? '' : 's'}`, x.committee)), ...it.slice(0, 4).flatMap((i, n) => n ? [el('br'), i] : [i]))));
      } catch { $('#s4').textContent = '読みこめませんでした。' }
      if (!q) { $('#s2').textContent = '言葉を入れると、国会の発言もさがします。'; return }
      try {
        const u = 'https://kokkai.ndl.go.jp/api/speech?' + new URLSearchParams({ any: q, maximumRecords: 20, recordPacking: 'json' });
        const j = await get(u); if (me !== seq) return;
        // 国会議員と大臣の発言を先に出す(同じ仲間の中では新しい順のまま)
        const dare = x => (x.speakerPosition || '').includes('大臣') ? '大臣など' : x.speakerGroup ? '国会議員' : /参考人|公述人/.test(x.speakerRole || '') ? '呼ばれて話した人' : x.speakerPosition || x.speakerRole ? '役所の人など' : '';
        const saki = x => /国会議員|大臣/.test(dare(x)) ? 0 : 1;
        const rec = (j.speechRecord || []).filter(x => x.speaker && x.speaker !== '会議録情報').sort((a, b) => saki(a) - saki(b)).slice(0, 10);
        $('#s2').textContent = rec.length ? `発言は全部で${(+j.numberOfRecords).toLocaleString()}件。新しいものから${rec.length}件を出しています。` : '見つかりませんでした。';
        $('#l2').replaceChildren(...rec.map(x => {
          // さがした言葉の前後だけを出し、言葉を太字にする
          const t = x.speech.replace(/^○\S*\s+/, '').replace(/\s+/g, ' '), i = t.indexOf(q), a = Math.max(0, i - 30), s = t.slice(a, a + 90);
          const naka = i < 0 ? [s] : s.split(q).flatMap((x, n) => n ? [el('b', { textContent: q }), x] : [x]);
          return el('article', { className: 'res' }, el('h3', {}, x.speaker, el('small', { textContent: dare(x) ? `(${dare(x)})` : '' })),
            el('p', { className: 'when', textContent: `${day(x.date)} ${x.nameOfHouse} ${x.nameOfMeeting}　${x.speakerGroup || x.speakerPosition || x.speakerRole || ''}` }), el('p', {}, `「${a ? '…' : ''}`, ...naka, '…」'), link(x.speechURL, '会議録で前後を読む'));
        }));
        const oku = [...$('#l2').children].slice(3);
        if (oku.length) { oku.forEach(x => x.hidden = true); $('#l2').append(el('button', { type: 'button', className: 'btn', textContent: `もっと見る(あと${oku.length}件)`, onclick: e => { oku.forEach(x => x.hidden = false); e.target.remove() } })) }
      } catch { if (me === seq) $('#s2').textContent = '国会の記録に、いまつながりません。少し待ってから、もう一度ためしてください。' }
    };
    sf.onsubmit = ev => { ev.preventDefault(); run() };
    $$('.chips button').forEach(b => b.onclick = () => { $('#sq').value = b.dataset.q; run() });
    sp.onchange = () => { area(); run() }; sd.onchange = run;
    const p0 = u0.get('p') || (d0 && 'fukuoka'); // 前のリンク(?d=地区)は福岡県だけだった
    if (G[p0]) sp.value = p0;
    area();
    if (d0) { sd.value = d0; if (sd.selectedIndex < 0) sd.value = '' }
    if (q0) $('#sq').value = q0;
    if (q0 || sd.value) run();
  }

  // 国会議員の発言。会議ごとに、いちばん長い発言を1つ出す
  const kf = $('#kf');
  if (kf) {
    let seq = 0;
    const run = async () => {
      const q = $('#kq').value.trim(), me = ++seq, st = $('#ks');
      st.textContent = '会議録をさがしています。';
      try {
        const j = await get('https://kokkai.ndl.go.jp/api/speech?' + new URLSearchParams({ speaker: kf.dataset.n, nameOfHouse: kf.dataset.h, ...(q && { any: q }), maximumRecords: 60, recordPacking: 'json' }));
        if (me !== seq) return;
        const M = new Map();
        (j.speechRecord || []).filter(x => x.speaker === kf.dataset.n).forEach(x => { if (!M.has(x.issueID) || M.get(x.issueID).speech.length < x.speech.length) M.set(x.issueID, x) });
        const rec = [...M.values()].slice(0, 5);
        st.textContent = rec.length ? `新しいほうから${rec.length}回の会議です。${q ? '' : '1回につき、いちばん長い発言の始まりを出しています。'}` : q ? 'その言葉の発言は見つかりませんでした。' : `${kf.dataset.h}の会議録に、発言は見つかりませんでした。`;
        $('#kl').replaceChildren(...rec.map(x => {
          const t = x.speech.replace(/^○\S*\s+/, '').replace(/\s+/g, ' '), i = q ? bun(t, Math.max(0, t.indexOf(q))) : 0, [y, m, d] = x.date.split('-');
          return el('article', { className: 'res' }, el('h3', { textContent: x.nameOfMeeting }), el('p', { className: 'when', textContent: `${y}年${+m}月${+d}日 ${x.nameOfHouse}` }),
            el('p', { textContent: `「${i ? '…' : ''}${t.slice(i, i + 130)}${t.length > i + 130 ? '…' : ''}」` }), link(x.speechURL, '会議録で前後を読む'));
        }));
      } catch { if (me === seq) st.textContent = '国会の記録に、いまつながりません。少し待ってから、もう一度ためしてください。' }
    };
    kf.onsubmit = ev => { ev.preventDefault(); run() };
    $('#kd').addEventListener('toggle', () => { if ($('#kd').open && !seq) run() });
  }
  const v0 = $('#v0');
  if (v0) v0.querySelector('button').onclick = async ev => {
    const st = v0.querySelector('p'), W = { a: '賛成', h: '反対', n: '投票なし' };
    st.textContent = '読みこんでいます。';
    try {
      const r = (await get(R + 'data/kokkai.json')).votes.filter(v => v.kai !== +v0.dataset.kai && W[v.by[v0.dataset.i]]);
      st.textContent = r.length ? `${r.length}件。` : 'その前の国会の投票は、ありませんでした。'; ev.target.remove();
      v0.querySelector('ul').replaceChildren(...r.map(v => { const [y, m, d] = v.date.split('-'); return el('li', {}, el('b', { className: 'vt', textContent: W[v.by[v0.dataset.i]] }), ' ', link(`saiketsu.html#v${v.id}`, v.easy || v.title), ' ', el('span', { className: 'when', textContent: `${y}年${+m}月${+d}日` })) }));
    } catch { st.textContent = '読みこめませんでした。もう一度押してください。' }
  };

  // えらんだ議会の、請願・陳情の提出先を出す
  const sg = $('#sg'), ks = $('#tk') || $('#ok');
  if (sg && ks) {
    const G = JSON.parse(sg.textContent), cj = $('#cj'), t0 = cj?.textContent, o0 = $('.ou').textContent;
    if ($('#ow')) { $('#ow').addEventListener('change', () => f()); $('#oc').addEventListener('input', () => f()) }
    const f = () => {
      const g = G[ks.value], n = ks.selectedOptions[0].textContent;
      if ($('#ow')?.value === 's') { $('.ou').textContent = `市や町のことは、「${$('#oc').value.trim() || '市の名前'} 議会 陳情」でさがします。`; return }
      $('.ou').replaceChildren(g ? Object.assign(link(g[0], n + '議会の提出先を開く'), { className: 'btn main' }) : o0 || '上で議会をえらぶと、ここに提出先のリンクが出ます。');
      if (!cj) return;
      cj.textContent = g ? t0.replace('（　　　　）', n) : t0;
      $('#tn').textContent = !g ? '' : g[1] ? `${n}議会は、領収書をもうネットで公開しています(2026年の市民オンブズマンの調査)。` : `${n}議会は、領収書をネットでぜんぶは公開していません(2026年の市民オンブズマンの調査)。`;
    };
    ks.addEventListener('change', f); f();
  }

  // お願いの下書き
  const of = $('#of');
  if (of) {
    const f = () => {
      const o = $('#ok').selectedOptions[0], shi = $('#ow').value === 's', kn = shi ? $('#oc').value.trim() || '○○市' : o.value ? o.textContent : '○○県';
      $('#olk').hidden = shi; $('#ols').hidden = !shi;
      const [a, b, c] = ['#o1', '#o2', '#o3'].map(i => $(i).value.trim());
      $('#ot').textContent = `　　　　年　　月　　日\n${kn}議会議長　様\n\n　　　　住所\n　　　　氏名\n\n陳情書\n\n【お願いすること(要旨)】\n${a}\n\n【理由】\n${[b, c].filter(x => x).join('\n')}`;
      const nashi = [a, b].map((x, i) => x ? '' : i + 1).filter(x => x);
      $('#om').textContent = nashi.length ? `${nashi.join('と')}が、まだ書かれていません。` : '';
      $('#o1').placeholder = shi ? '例: 近くの公園にトイレを作ってください' : '例: 高校生のバスと電車の通学定期代を助けてください';
      $('#o2').placeholder = shi ? '例: トイレがなくて、小さい子と長くいられません' : '例: 定期代が高くて、行きたい高校をあきらめた友だちがいます';
    };
    of.oninput = of.onchange = f; of.onsubmit = ev => ev.preventDefault(); f();
  }

  // クイズ
  const qz = $('#qz');
  if (qz) {
    const Q = JSON.parse($('#qd').textContent); let i = 0, ok = 0;
    const show = () => {
      if (i === Q.length) {
        const b = el('button', { className: 'btn main', type: 'button', textContent: '友だちにも出す' });
        b.onclick = () => share(b, `税金と1票のクイズ、${Q.length}問中${ok}問正解でした。`);
        qz.replaceChildren(el('h2', { textContent: `${Q.length}問中、${ok}問正解`, tabIndex: -1 }),
          el('p', { textContent: 'ここまで読んだあなたは、もう昨日より税金の使い道にくわしくなっています。次は、自分の県を見るか、お願いの文を作ってみませんか。' }),
          el('p', { className: 'go' }, b, Object.assign(link(R + 'ken/index.html', '自分の県を見る'), { className: 'btn' }), Object.assign(link(R + 'onegai.html', 'お願いの文を作る'), { className: 'btn' })));
        qz.firstChild.focus(); return;
      }
      const q = Q[i], fb = el('div'), op = el('div', { className: 'opts' });
      q.a.forEach((a, k) => {
        const b = el('button', { type: 'button', textContent: a });
        b.onclick = () => {
          const good = k === q.c; ok += good;
          [...op.children].forEach((x, n) => { x.disabled = true; if (n === q.c) x.className = 'ok' });
          const nx = el('button', { className: 'btn main', type: 'button', textContent: i + 1 < Q.length ? '次の問題' : '結果を見る' });
          nx.onclick = () => { i++; show() };
          fb.replaceChildren(el('p', {}, el('b', { textContent: good ? '正解。' : `答えは「${q.a[q.c]}」。` }), q.t), el('p', { className: 'go' }, nx, Object.assign(link(R + q.u, q.l), { className: 'btn' })));
          nx.focus();
        };
        op.append(b);
      });
      const h = el('h2', { textContent: q.q, tabIndex: -1 });
      qz.replaceChildren(el('p', { className: 'when', textContent: `${i + 1} / ${Q.length}` }), h, op, fb);
      if (i) h.focus();
    };
    show();
  }
})();
