// 이용 조건 요약표를 그립니다.  node table.cjs [ko|ja|en]  ->  ../../export/TERMS_summary.png (한국어), ../vrchat/out/TERMS_summary_*.png (일본어, 영어)
// 허가 여부를 바꾸려면 아래 ITEMS 의 'ok' | 'no' | 'ask' 와 문구를 고치고, 이용약관과 VRM 설정도 같이 맞출 것
const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
const LANG = process.argv[2] || 'ko', OUT = process.argv[3] || path.join(__dirname, LANG === 'ko' ? '../../export/TERMS_summary.png' : `../vrchat/out/TERMS_summary_${LANG}.png`);

// ---------------------------------------------------------------- 아이콘 (64 x 64)
// 단발머리 캐릭터: x, y 는 머리 가운데, s 는 크기
const girl = (x, y, s = 1, { fill = 'var(--ink)', face = '#fff', body = true } = {}) => `<g transform="translate(${x} ${y}) scale(${s})">${body ? `<path fill="${fill}" d="M-14 25C-14 14-8 11.500 0 11.500S14 14 14 25Z"/>` : ''}<path fill="${fill}" stroke="#fff" stroke-width="1.600" paint-order="stroke" d="M-12 9C-15-9-7-13.500 0-13.500S15-9 12 9C9 11-9 11-12 9Z"/><path fill="${face}" d="M-7.200 1.500C-4-.2-1.500-3-.6-5.800 1.500-2.500 4-.3 7.200.8 7.400 6 4 9 0 9S-7.400 6-7.200 1.500Z"/></g>`;
const man = (x, y, s = 1) => `<g transform="translate(${x} ${y}) scale(${s})" fill="var(--ink)"><circle cy="-6" r="6"/><path d="M-10 15C-10 6-6 2.500 0 2.500S10 6 10 15Z"/></g>`;
const L = (d, w = 3.6) => `<path d="${d}" fill="none" stroke="var(--ink)" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"/>`;
const F = (d, c = 'var(--ink)') => `<path d="${d}" fill="${c}"/>`;
const up = (x, y) => `<g transform="translate(${x} ${y})"><circle r="10.500" fill="var(--ink)" stroke="#fff" stroke-width="2"/><path d="M0 5V-5M-4.500-.8 0-5.300 4.500-.8" fill="none" stroke="#fff" stroke-width="2.800" stroke-linecap="round" stroke-linejoin="round"/></g>`;
const folder = F('M6 18C6 15.500 7.500 14 10 14H24L29 19H54C56.500 19 58 20.500 58 23V50C58 52.500 56.500 54 54 54H10C7.500 54 6 52.500 6 50Z');
const share = (x, y) => `<g transform="translate(${x} ${y})"><circle r="10.500" fill="var(--ink)" stroke="#fff" stroke-width="2"/><g stroke="#fff" stroke-width="2" fill="#fff"><path d="M-4 0 4-4.500M-4 0 4 4.500"/><circle cx="-4" r="1.900"/><circle cx="4" cy="-4.500" r="1.900"/><circle cx="4" cy="4.500" r="1.900"/></g></g>`;
const heart = (x, y, s) => `<path transform="translate(${x} ${y}) scale(${s})" fill="var(--ink)" d="M0 9C-13 0-10-9-4.500-9-1.800-9 0-6.800 0-5.200 0-6.800 1.800-9 4.500-9 10-9 13 0 0 9Z"/>`;
const hoodie = (x, y, s, fill = 'var(--ink)') => `<g transform="translate(${x} ${y}) scale(${s})"><path fill="${fill}" stroke="var(--ink)" stroke-width="2.600" stroke-linejoin="round" d="M-8-15 -20-9 -24 8 -16 10 -13 0V17H13V0L16 10 24 8 20-9 8-15C5-9-5-9-8-15Z"/></g>`;
const ICON = {
  A: man(32, 27, 1.75),
  B: F('M14 8H50V56H37V46H27V56H14Z') + [15, 24, 33].map(y => [20, 29.5, 39].map(x => `<rect x="${x}" y="${y}" width="5.500" height="5" fill="#fff"/>`).join('')).join(''),
  C: `<path d="M10 9H54C56 9 57 10 57 12V44C57 46 56 47 54 47H27L17 56V47H10C8 47 7 46 7 44V12C7 10 8 9 10 9Z" fill="none" stroke="var(--ink)" stroke-width="3.600" stroke-linejoin="round"/>` + girl(32, 26, .8) + up(54, 48),
  D: L('M8 11H56V44H8ZM24 55H40M32 45V54') + girl(32, 24, .74) + up(54, 48),
  E: L('M20 32 46 14M20 32 46 50', 3) + girl(17, 29, .86) + man(50, 14, .74) + man(50, 48, .74),
  F: heart(40, 38, 1.9) + heart(18, 19, 1.05),
  G: [1, -1].map(k => `<g transform="translate(32 32) scale(${k} 1) rotate(45)"><path fill="var(--ink)" stroke="#fff" stroke-width="1.600" paint-order="stroke" d="M-3.600 12V-24L0-31 3.600-24V12Z"/><path fill="var(--ink)" d="M-10 11H10V15.500H-10ZM-2.600 15H2.600V26H-2.600Z"/><circle cy="27" r="3.800" fill="var(--ink)"/></g>`).join(''),
  H: man(32, 17, 1.05) + F('M12 32H52L48 40H46V57H18V40H16Z') + `<path d="M27 46H37" stroke="#fff" stroke-width="3" stroke-linecap="round"/>`,
  I: L('M10 18H54M10 32H54M10 46H54') + [[40, 18], [22, 32], [44, 46]].map(([x, y]) => `<circle cx="${x}" cy="${y}" r="5.600" fill="#fff" stroke="var(--ink)" stroke-width="3.600"/>`).join(''),
  J: girl(13, 28, .84) + L('M28 33H34.500M31.500 29 35.500 33 31.500 37', 3) + girl(51, 28, .84).replace('M-12 9C-15-9-7-13.500 0-13.500S15-9 12 9C9 11-9 11-12 9Z', 'M-12.500 23C-16-9-7-13.500 0-13.500S16-9 12.500 23C10 24.500 8 24 7.500 22V9H-7.500V22C-8 24-10 24.500-12.500 23Z'),
  K: F('M8 20H22C19 12 24 8 28 8S37 12 34 20H46V32C54 29 58 34 58 38S54 47 46 44V56H8Z') + girl(27, 35, .62, { fill: '#fff', face: 'var(--ink)' }),
  L: man(15, 25, 1) + man(49, 25, 1) + L('M22 49H42M37.5 44.500 42 49 37.500 53.500', 3.2),
  M: folder + girl(32, 33, .72, { fill: '#fff', face: 'var(--ink)' }) + share(52, 14),
  N: folder + girl(27, 34, .66, { fill: '#fff', face: 'var(--ink)' }) + `<path d="M43 29 45 34 50 36 45 38 43 43 41 38 36 36 41 34Z" fill="#fff"/>` + share(52, 14),
  O: L('M7 13H57V51H7Z') + F('M26 22 44 32 26 42Z'),
  P: F('M6 14C15 10 25 11 31 16V54C25 49 15 48 6 52ZM58 14C49 10 39 11 33 16V54C39 49 49 48 58 52Z') + `<g stroke="#fff" stroke-width="2.600" stroke-linecap="round"><path d="M12 22 25 24M12 30 25 32M39 40 52 38"/></g>` + girl(45.5, 24, .42, { fill: '#fff', face: 'var(--ink)' }),
  Q: girl(32, 20, .98) + F('M12 47C12 43 52 43 52 47V54C52 59 12 59 12 54Z') + `<path d="M12 47.500C14 51 50 51 52 47.500" fill="none" stroke="#fff" stroke-width="2"/>`,
  R: L('M7 10H57V54H7Z') + F('M7 10H57V20H7Z') + `<g fill="#fff"><circle cx="14" cy="15" r="1.900"/><circle cx="20" cy="15" r="1.900"/><circle cx="26" cy="15" r="1.900"/></g>` + girl(32, 34, .74),
  S: girl(11, 27, .74) + L('M24 32H29.500M27 28.500 30.500 32 27 35.500', 3) + hoodie(49, 32, .6),
  T: hoodie(32, 34, 1.08) + `<path d="M50 4 52 10 58 12 52 14 50 20 48 14 42 12 48 10Z" fill="var(--ink)"/>`,
  U: L('M11 56 15 42 45 12C48 9 55 16 52 19L22 49Z') + L('M39 18 46 25') + F('M11 56 13.500 47 20 53.500Z'),
  V: `<circle cx="32" cy="32" r="24" fill="none" stroke="var(--ink)" stroke-width="4.400"/>` + L('M41 24.500C35 17 21 20 21 32S35 47 41 39.500', 5),
  W: man(14, 40, .95) + man(50, 40, .95) + L('M16 20C22 9 42 9 48 20M49.500 12V21H40.500', 3.4),
};

// ---------------------------------------------------------------- 내용: 허가 여부는 여기 한 군데에만 적고, 말은 아래에서 언어별로
const OK = { M: 'no', N: 'no', H: 'ask', W: 'ask' }, SPLIT = [['AB', 'CDE', 'FGH', 'IJKL'], ['MN', 'OPQR', 'STU', 'VW']];
const TEXT = {
  ko: { ok: '허가', no: '불허', ask: '문의', free: '자유', title: '한서현 3D 모델 이용 조건 요약표', lead: '요약한 표입니다. 정확한 조건은 함께 들어 있는 이용약관을 확인해 주세요.',
    foot: ['<b>문의</b> 표시가 있는 항목은 이용하기 전에 권리자에게 먼저 물어봐 주세요.<br><b>혐오 표현</b>과 법을 어기는 이용은 모든 경우에 금지합니다.', '<b>권리자</b> youngbin201<br>VN3 라이선스 양식을 바탕으로 만들었습니다.'],
    heads: ['1. 이용 주체', '2. 온라인 서비스에 업로드', '3. 민감한 표현', '4. 가공', '5. 재배포와 배포', '6. 작품과 제품에 사용', '7. 2차 창작 (영리·비영리 배포 모두)', '8. 그 밖의 조건'],
    A: ['개인 이용', '영리·비영리 모두'], B: ['법인 이용', '영리·비영리 모두'], C: ['소셜 플랫폼에<br>업로드'], D: ['온라인 게임 플랫폼에<br>업로드'], E: ['서비스 안에서<br>다른 사람이 이용', '공개 아바타 포함'], F: ['성적 표현'], G: ['폭력적 표현'], H: ['정치·종교 활동'], I: ['조정'], J: ['개변'], K: ['다른 데이터를<br>고치는 데 이용'], L: ['조정·개변을<br>외부에 맡기기'],
    M: ['원본 그대로 재배포·판매'], N: ['고친 데이터 배포·판매'], O: ['영상·방송'], P: ['출판물·<br>전자출판물'], Q: ['굿즈·<br>입체 조형물'], R: ['게임·앱에<br>넣기'], S: ['메시·웨이트를<br>가져다 만든 의상'], T: ['규격에 맞춰 새로<br>만든 의상·텍스처'], U: ['캐릭터를 소재로 한<br>2차 창작'], V: ['크레딧 표기', '적지 않아도 됨'], W: ['권리·의무의 양도'] },
  ja: { ok: '許可', no: '不許可', ask: '要問合せ', free: '任意', title: 'ハン・ソヒョン 3Dモデル 利用条件一覧', lead: '要約した表です。正確な条件は、付属の利用規約をご確認ください。',
    foot: ['<b>要問合せ</b>の項目は、利用する前に権利者へお問い合わせください。<br><b>ヘイト表現</b>と法令に違反する利用は、すべての場合で禁止します。', '<b>権利者</b> youngbin201<br>VN3ライセンスの形式をもとに作成しました。'],
    heads: ['1. 利用主体', '2. オンラインサービスへのアップロード', '3. センシティブな表現', '4. 加工', '5. 再配布・配布', '6. 作品・製品への利用', '7. 二次創作（営利・非営利の頒布とも）', '8. その他の条件'],
    A: ['個人利用', '営利・非営利とも'], B: ['法人利用', '営利・非営利とも'], C: ['ソーシャル<br>プラットフォーム'], D: ['オンラインゲーム<br>プラットフォーム'], E: ['サービス内での<br>第三者の利用', 'Publicアバターを含む'], F: ['性的表現'], G: ['暴力的表現'], H: ['政治・宗教活動'], I: ['調整'], J: ['改変'], K: ['他データの<br>改変に利用'], L: ['調整・改変の<br>外部委託'],
    M: ['未改変での再配布・販売'], N: ['改変データの配布・販売'], O: ['映像・<br>配信・放送'], P: ['出版物・<br>電子出版物'], Q: ['グッズ・<br>立体物'], R: ['ゲーム等への<br>組み込み'], S: ['メッシュ等を<br>流用した衣装'], T: ['規格に合わせた<br>新規衣装など'], U: ['キャラクターの<br>二次創作'], V: ['クレジット表記', '記載しなくてもよい'], W: ['権利義務の譲渡'] },
  en: { ok: 'Allowed', no: 'Not allowed', ask: 'Ask first', free: 'Optional', title: 'Han Seohyun 3D Model: Terms at a Glance', lead: 'This is a summary. For the exact conditions, please read the enclosed Terms of Use.',
    foot: ['Items marked <b>Ask first</b>: please contact the rights holder before use.<br><b>Hate speech</b> and unlawful use are forbidden in every case.', '<b>Rights holder</b> youngbin201<br>Based on the format of the VN3 License.'],
    heads: ['1. Who may use it', '2. Uploading to online services', '3. Sensitive expression', '4. Editing', '5. Redistribution', '6. Use in works and products', '7. Derivative works (free or commercial)', '8. Other'],
    A: ['Individuals', 'Commercial use included'], B: ['Companies', 'Commercial use included'], C: ['Social<br>platforms'], D: ['Online game<br>platforms'], E: ['Use by others<br>inside a service', 'Public avatars included'], F: ['Sexual<br>expression'], G: ['Violent<br>expression'], H: ['Politics,<br>religion'], I: ['Adjusting'], J: ['Modifying'], K: ['To modify<br>other data'], L: ['Hiring others<br>to edit'],
    M: ['Redistributing it<br>unchanged'], N: ['Distributing<br>modified data'], O: ['Videos,<br>streams'], P: ['Books,<br>e-books'], Q: ['Goods,<br>figures'], R: ['Games,<br>software'], S: ['Outfits using its<br>mesh or weights'], T: ['New outfits and<br>textures to fit it'], U: ['Fan works'], V: ['Credit', 'You need not give one'], W: ['Transfer of rights'] },
};
const X = TEXT[LANG], T = { ok: X.ok, no: X.no, ask: X.ask };
const side = (w, o) => w.map((ks, i) => [X.heads[o + i], [...ks].map(k => [k, X[k][0], OK[k] || 'ok', X[k][1], k === 'V' ? X.free : ''])]), LEFT = side(SPLIT[0], 0), RIGHT = side(SPLIT[1], 4);
const MARK = { ok: '<circle cx="10" cy="10" r="6.500"/>', no: '<path d="M4.500 4.500 15.500 15.500M15.500 4.500 4.500 15.500"/>', ask: '<path d="M6 7.200C6 2.500 14 2.500 14 7.200 14 10.200 10 10 10 13"/><path d="M10 17V17.200"/>' };
const cell = ([k, t, v, sub, word]) => `<div class="c ${v}"><div class="t"><b>${k}</b><span>${t}</span></div><svg class="i" viewBox="0 0 64 64">${ICON[k]}</svg><div class="v"><svg viewBox="0 0 20 20">${MARK[v]}</svg>${word || T[v]}</div>${sub ? `<div class="s">${sub}</div>` : ''}</div>`;
const sect = ([h, cs]) => `<section><h2>${h}</h2><div class="g" style="grid-template-columns:repeat(${cs.length},1fr)">${cs.map(cell).join('')}</div></section>`;
const font = w => `@font-face{font-family:P;font-weight:${w[1]};src:url(data:font/woff2;base64,${fs.readFileSync(path.join(__dirname, `font/Pretendard${LANG === 'ja' ? 'JP' : ''}-${w[0]}.woff2`)).toString('base64')})}`;
const html = `<!doctype html><meta charset="utf-8"><style>${[['Medium', 500], ['Bold', 700], ['ExtraBold', 800]].map(font).join('')}
*{box-sizing:border-box;margin:0}:root{--ink:#20242c;--ok:#0b7a53;--no:#c8292f;--ask:#a85a00}
body{width:1000px;height:1000px;padding:34px 34px 26px;background:#fff;color:var(--ink);font:500 14px/1.3 P;display:flex;flex-direction:column;word-break:keep-all}${LANG === 'ja' ? '.t{font-size:12.500px;letter-spacing:-.05em;line-break:strict}.v{font-size:15px}h2{letter-spacing:-.03em}' : LANG === 'en' ? '.v{font-size:15px;letter-spacing:-.02em}.v svg{width:14px;height:14px}.s{font-size:11.500px;letter-spacing:-.02em}.k span{font-size:14px;white-space:nowrap}h1{font-size:25px;white-space:nowrap}header p{font-size:13px;white-space:nowrap}.k{gap:6px}' : ''}
header{display:flex;justify-content:space-between;align-items:flex-end;padding-bottom:16px;border-bottom:3px solid var(--ink)}
h1{font:800 31px/1.15 P;letter-spacing:-.02em}header p{margin-top:7px;font-size:15.500px;color:#4c5361}
.k{display:flex;gap:8px}.k span,.v{display:flex;align-items:center;gap:5px;font-weight:800}.k span{font-size:15px;padding:6px 12px 6px 9px;border-radius:99px;color:#fff}.k svg,.v svg{width:17px;height:17px;fill:none;stroke:currentColor;stroke-width:3;stroke-linecap:round}
.k .ok{background:var(--ok)}.k .no{background:var(--no)}.k .ask{background:var(--ask)}
main{flex:1;display:grid;grid-template-columns:1fr 1fr;gap:26px;padding-top:16px}main>div{display:flex;flex-direction:column;justify-content:space-between}
h2{font:700 16px/1 P;margin-bottom:8px}.g{display:grid;border:1.500px solid var(--ink);border-radius:9px;overflow:hidden}
.c{display:flex;flex-direction:column;align-items:center;text-align:center;border-left:1.500px solid var(--ink);min-width:0}.c:first-child{border-left:0}
.t{width:100%;height:42px;display:flex;align-items:center;justify-content:center;gap:6px;padding:0 5px;font-size:13.500px;font-weight:700;line-height:1.22;letter-spacing:-.02em;text-align:left;border-bottom:1.500px solid var(--ink)}.t b{font:800 15px/1 P}
.i{width:62px;height:62px;margin:8px 0 7px;overflow:visible}.v{width:100%;height:29px;justify-content:center;font-size:17px;color:#fff;margin-top:auto}.s{width:100%;height:22px;font-size:12.500px;line-height:22px;font-weight:700}
.ok .v{background:var(--ok)}.no .v{background:var(--no)}.ask .v{background:var(--ask)}.ok .s{background:var(--ok);color:#fff;height:18px;line-height:12px}.c:has(.s) .v{height:26px}
.g:has(.s) .c:not(:has(.s)) .v{height:44px}
footer{margin-top:16px;padding-top:12px;border-top:1.500px solid #c9ced8;display:flex;justify-content:space-between;gap:20px;font-size:13.500px;line-height:1.45;color:#4c5361}footer b{color:var(--ink)}
</style><body><header><div><h1>${X.title}</h1><p>${X.lead}</p></div><div class="k">${Object.keys(T).map(k => `<span class="${k}"><svg viewBox="0 0 20 20">${MARK[k]}</svg>${T[k]}</span>`).join('')}</div></header>
<main><div>${LEFT.map(sect).join('')}</div><div>${RIGHT.map(sect).join('')}</div></main>
<footer><div>${X.foot[0]}</div><div style="text-align:right">${X.foot[1]}</div></footer></body>`;
(async () => { const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1000, height: 1000 }, deviceScaleFactor: 2 }); await p.setContent(html); await p.evaluate(() => document.fonts.ready);
  const bad = await p.evaluate(() => [...document.querySelectorAll('.t,.v,.s,h1,h2,header,main,footer')].filter(e => e.scrollWidth > e.clientWidth + 1 || e.scrollHeight > e.clientHeight + 1).map(e => e.className + ' ' + e.textContent.slice(0, 40)).concat(document.documentElement.scrollHeight > 1000 ? ['페이지가 길다 ' + document.documentElement.scrollHeight] : []));
  await p.screenshot({ path: OUT }); await b.close(); console.log(OUT, bad.length ? bad : '넘침 없음'); })();
