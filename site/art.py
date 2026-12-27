"""絵(SVG)。税金を「山から町へ流れる川」に見立てる。色は style.css と同じ系統。"""


def tree(x, y, s=1.0, c='#5fb57c', d='#469a66'):
    return (f'<g transform="translate({x} {y}) scale({s})"><path d="M-3 0h6v-22h-6z" fill="#a9805a"/>'
            f'<path d="M0-74c17 0 27 14 24 29 9 8 4 27-12 27h-24c-16 0-21-19-12-27-3-15 7-29 24-29z" fill="{c}"/>'
            f'<path d="M4-74c14 2 23 15 20 29 9 8 4 27-12 27h-8c13-9 16-24 8-32 4-9 0-19-8-24z" fill="{d}"/></g>')


def house(x, y, roof, s=1.0):
    return (f'<g transform="translate({x} {y}) scale({s})"><path d="M-24 0v-30q0-3 3-3h42q3 0 3 3v30z" fill="#fffaf0"/><path d="M8-33h13q3 0 3 3v30H8z" fill="#f1e6d3"/>'
            f'<path d="M-32-29q-3-3 1-6l27-21q4-3 8 0l27 21q4 3 1 6z" fill="{roof}"/><path d="M-6 0v-16q0-6 6-6t6 6v16z" fill="#b98a62"/><rect x="-19" y="-24" width="9" height="9" rx="2" fill="#9fd8ee"/><rect x="11" y="-24" width="9" height="9" rx="2" fill="#9fd8ee"/></g>')


def boat(x, y, s=1.0, c='#fff'):
    return (f'<g transform="translate({x} {y}) scale({s})"><path d="M-34 0q34 7 68 0-6 17-16 17h-36q-10 0-16-17z" fill="{c}"/><path d="M4 3q16 0 30-3-6 17-16 17H2q6-7 2-14z" fill="#f3dcc0"/>'
            f'<circle cx="0" cy="-15" r="17" fill="#ffd257"/><path d="M8-30a17 17 0 0 1 0 30 21 21 0 0 0 0-30z" fill="#f5b83a"/><path d="M-6-24l6 8 6-8M0-16v10M-6-14H6M-6-9H6" stroke="#8a5a14" stroke-width="2.4" fill="none" stroke-linecap="round" stroke-linejoin="round"/></g>')


HERO = f'''<svg class="scene" viewBox="0 0 1440 520" preserveAspectRatio="xMidYMax slice" role="img" aria-label="山から流れる川に、お金をのせた小さな船がうかび、学校や病院や家のある町へ向かっている絵">
<circle cx="1130" cy="92" r="52" fill="#ffd257"/><circle cx="1130" cy="92" r="74" fill="#ffd257" opacity=".25"/>
<g fill="#fff"><path d="M190 120q4-30 36-28 14-24 42-14 26 4 26 26 26 2 24 20H196q-8 0-6-4z"/><path d="M900 74q3-20 24-19 10-16 30-9 18 3 18 18 18 1 17 13h-85q-5 0-4-3z" opacity=".85"/></g>
<path d="M0 300q150-120 330-60 130-130 330-70 150-90 330 10 190-80 450 60v280H0z" fill="#c4e8c9"/>
<path d="M0 350q220-90 470-20 230-90 480 0 230-70 490 10v180H0z" fill="#a3d9ab"/>
<path d="M716 262q34 22-6 46-70 40 40 82 130 46-70 130h360q40-90-130-142-110-32-40-76 34-30-154-40z" fill="#8fd3ee"/>
<path d="M758 280q14 16-10 34-46 36 49 70 120 44 10 136h70q100-92-60-140-90-32-28-72 14-18-31-28z" fill="#b6e4f6"/>
<path d="M0 420q200-70 430-24 190 34 270 124H0z" fill="#7cc78d"/><path d="M1440 400q-200-70-400 2 60 50 30 118h370z" fill="#7cc78d"/>
{tree(70, 420, 1.1)}{tree(140, 408, .8, '#7ac48f', '#5fb07a')}{tree(560, 340, .7, '#7ac48f', '#5fb07a')}{tree(610, 350, .55)}{tree(960, 335, .6)}{tree(1390, 408, 1.15)}{tree(1325, 392, .8, '#7ac48f', '#5fb07a')}
<g transform="translate(300 412)"><path d="M-72 0v-52q0-4 4-4h136q4 0 4 4v52z" fill="#fffaf0"/><path d="M-20-56v-26q0-4 4-4h32q4 0 4 4v26z" fill="#fff3dc"/><path d="M-26-84q-3-3 1-5L-3-106q3-3 6 0l22 17q4 2 1 5z" fill="#ff9d7e"/><circle cy="-68" r="8" fill="#fff"/><path d="M0-73v5h4" stroke="#7a6a58" stroke-width="2" fill="none" stroke-linecap="round"/><g fill="#9fd8ee"><rect x="-62" y="-44" width="14" height="12" rx="3"/><rect x="-40" y="-44" width="14" height="12" rx="3"/><rect x="26" y="-44" width="14" height="12" rx="3"/><rect x="48" y="-44" width="14" height="12" rx="3"/><rect x="-62" y="-22" width="14" height="12" rx="3"/><rect x="48" y="-22" width="14" height="12" rx="3"/></g><path d="M-11 0v-22q0-11 11-11T11-22V0z" fill="#b98a62"/></g>
<g transform="translate(1180 392)"><path d="M-48 0v-76q0-5 5-5h86q5 0 5 5v76z" fill="#fffaf0"/><path d="M22-81h21q5 0 5 5v76H22z" fill="#f1e6d3"/><circle cy="-60" r="13" fill="#ffe3da"/><path d="M0-68v16M-8-60H8" stroke="#ef7d5f" stroke-width="5" stroke-linecap="round"/><g fill="#9fd8ee"><rect x="-38" y="-40" width="13" height="13" rx="3"/><rect x="-16" y="-40" width="13" height="13" rx="3"/><rect x="6" y="-40" width="13" height="13" rx="3"/></g><path d="M-10 0v-14q0-6 6-6h8q6 0 6 6v14z" fill="#b98a62"/></g>
{house(440, 408, '#ffb35c')}{house(1080, 398, '#ff9d7e', .9)}{house(1275, 400, '#7cb8e8', .95)}
{boat(742, 318, .55)}{boat(800, 392, .85)}{boat(872, 474, 1.25)}
<g fill="#fff"><circle cx="40" cy="478" r="5"/><circle cx="212" cy="466" r="5"/><circle cx="520" cy="486" r="5"/><circle cx="1240" cy="470" r="5"/><circle cx="1360" cy="484" r="5"/></g><g fill="#ff9d7e"><circle cx="110" cy="492" r="5"/><circle cx="380" cy="478" r="5"/><circle cx="1180" cy="490" r="5"/><circle cx="1410" cy="458" r="5"/></g></svg>'''

# 声が議会を動かしたこと: 1つずつの小さな絵
SPOT = {
    'naha': '<svg class="spot" viewBox="0 0 120 80" aria-hidden="true"><path d="M8 58Q2 18 42 12t70 22-20 42T8 58z" fill="#ffe3da"/><path d="M34 26l12-6q8 7 16 0l12 6 8 14-10 5-4-5v28H40V40l-4 5-10-5z" transform="translate(4 -2) scale(.95)" fill="#fff"/><path d="M46 18l8 10 8-10" stroke="#5a86c4" stroke-width="4" fill="none" stroke-linecap="round" stroke-linejoin="round" transform="translate(1 1)"/><path d="M52 28l4 12 4-12z" fill="#ef7d5f"/></svg>',
    'matsumoto': '<svg class="spot" viewBox="0 0 120 80" aria-hidden="true"><path d="M10 52Q6 14 50 10t60 26-16 38T10 52z" fill="#d9f1fb"/><g fill="none" stroke="#3b7f9c" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"><circle cx="38" cy="52" r="14"/><circle cx="82" cy="52" r="14"/><path d="M38 52l12-24h22l10 24M50 28l12 24h-24M62 52l12-24M46 28h9M72 28l-2-8h8"/></g></svg>',
    'fukuoka': '<svg class="spot" viewBox="0 0 120 80" aria-hidden="true"><path d="M8 50Q8 10 56 10t56 32-24 32T8 50z" fill="#e2f4d8"/><rect x="38" y="14" width="40" height="52" rx="6" fill="#fff"/><path d="M46 26h24M46 35h24M46 44h14" stroke="#8cc9a1" stroke-width="4" stroke-linecap="round"/><circle cx="76" cy="50" r="13" fill="#fff" stroke="#ef9a4a" stroke-width="5"/><path d="M86 60l9 9" stroke="#ef9a4a" stroke-width="6" stroke-linecap="round"/></svg>',
}
ACT = ['<svg class="spot" viewBox="0 0 120 80" aria-hidden="true"><path d="M8 50Q8 10 56 10t56 32-24 32T8 50z" fill="#fff0c2"/><rect x="34" y="18" width="52" height="48" rx="9" fill="#fff"/><path d="M34 33V27q0-9 9-9h34q9 0 9 9v6z" fill="#ff9d7e"/><path d="M50 49l8 8 14-15" stroke="#2f8f5f" stroke-width="6" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>',
       '<svg class="spot" viewBox="0 0 120 80" aria-hidden="true"><path d="M10 52Q6 14 50 10t60 26-16 38T10 52z" fill="#e2f4d8"/><path d="M60 68q-22-24-22-36a22 22 0 0 1 44 0q0 12-22 36z" fill="#5fb57c"/><circle cx="60" cy="32" r="9" fill="#fff"/></svg>',
       '<svg class="spot" viewBox="0 0 120 80" aria-hidden="true"><path d="M8 58Q2 18 42 12t70 22-20 42T8 58z" fill="#d9f1fb"/><circle cx="55" cy="36" r="17" fill="#fff" stroke="#5aa9cc" stroke-width="6"/><path d="M68 49l14 14" stroke="#5aa9cc" stroke-width="8" stroke-linecap="round"/></svg>']

_w = lambda c, x: f'<svg viewBox="0 0 64 64" aria-hidden="true"><circle cx="32" cy="32" r="30" fill="{c}"/>{x}</svg>'
# 「何を知りたい?」の絵
WART = {
    'okane': _w('#fff0c2', '<ellipse cx="32" cy="44" rx="16" ry="6" fill="#e8a93a"/><path d="M16 36v8a16 6 0 0 0 32 0v-8z" fill="#f2bd4f"/><ellipse cx="32" cy="36" rx="16" ry="6" fill="#ffd257"/><path d="M16 26v8a16 6 0 0 0 32 0v-8z" fill="#f2bd4f"/><ellipse cx="32" cy="26" rx="16" ry="6" fill="#ffe08a"/>'),
    'senkyo': _w('#ffe3da', '<rect x="16" y="18" width="32" height="30" rx="6" fill="#fff"/><path d="M16 27v-4q0-6 6-6h20q6 0 6 6v4z" fill="#ff9d7e"/><path d="M25 37l5 5 9-9" stroke="#2f8f5f" stroke-width="4" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'),
    'koyaku': _w('#e2f4d8', '<rect x="19" y="14" width="26" height="36" rx="5" fill="#fff"/><path d="M24 24l2 2 4-4M24 34l2 2 4-4" stroke="#2f8f5f" stroke-width="3" fill="none" stroke-linecap="round" stroke-linejoin="round"/><path d="M34 24h7M34 34h7M25 43h16" stroke="#8cc9a1" stroke-width="3" stroke-linecap="round"/>'),
    'giin': _w('#d9f1fb', '<path d="M14 48q0-14 18-14t18 14z" fill="#5aa9cc"/><circle cx="32" cy="24" r="9" fill="#ffe0c7"/><path d="M23 23q1-10 9-10t9 10q-9-5-18 0z" fill="#6b5a4c"/><path d="M29 35l3 5 3-5z" fill="#fff"/>'),
    'ken': _w('#e2f4d8', '<path d="M32 52q-15-16-15-25a15 15 0 0 1 30 0q0 9-15 25z" fill="#5fb57c"/><circle cx="32" cy="27" r="6" fill="#fff"/>'),
    'koe': _w('#fff0c2', '<path d="M14 20q0-6 6-6h24q6 0 6 6v14q0 6-6 6H31l-9 9v-9h-2q-6 0-6-6z" fill="#fff"/><path d="M32 34q-8-5-8-10a4 4 0 0 1 8-1 4 4 0 0 1 8 1q0 5-8 10z" fill="#ef7d5f"/>')}

LOGO = '<svg viewBox="0 0 32 32" aria-hidden="true"><circle cx="16" cy="16" r="16" fill="#ffd257"/><path d="M16 27V15" stroke="#237a52" stroke-width="3" stroke-linecap="round"/><path d="M16 17Q5 17 5 7q11-1 11 10z" fill="#5fb57c"/><path d="M16 15q0-9 10-10 1 11-10 10z" fill="#3f9d68"/></svg>'
FOOTART = f'<svg class="hills" viewBox="0 0 1440 130" preserveAspectRatio="xMidYMax slice" aria-hidden="true"><path d="M0 84q180-66 400-24 240-70 520-4 250-56 520 14v60H0z" fill="#c4e8c9"/>{tree(180, 96, .7)}{tree(236, 98, .5, "#7ac48f", "#5fb07a")}{house(1040, 88, "#ff9d7e", .8)}{tree(1110, 90, .65)}{tree(1250, 94, .5, "#7ac48f", "#5fb07a")}<path d="M0 108q260-40 560-10 300-36 880 0v32H0z" fill="#dff2dc"/></svg>'
