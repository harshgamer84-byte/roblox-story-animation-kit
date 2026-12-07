#!/usr/bin/env python3
"""Export 10 crisp, standalone reusable .svg 2D vector reference assets (characters, houses, clock tower,
town street skyline, mountains, weapons, guardian statue) into 02_asset_library/2d/svg_pack/."""
from pathlib import Path

OUT = Path('/home/antigravity/roblox-story-animation-kit/02_asset_library/2d/svg_pack')
OUT.mkdir(parents=True, exist_ok=True)


def char_svg(name, skin, shirt, pants, hair, accent, eye_glow=None):
    eyes = (
        f'<rect x="74" y="54" width="18" height="10" rx="3" fill="{eye_glow}"/>'
        f'<rect x="108" y="54" width="18" height="10" rx="3" fill="{eye_glow}"/>'
        if eye_glow else
        '<circle cx="84" cy="58" r="6" fill="#111827"/><circle cx="116" cy="58" r="6" fill="#111827"/>'
        '<circle cx="82" cy="56" r="2" fill="#FFF"/><circle cx="114" cy="56" r="2" fill="#FFF"/>'
    )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 280" width="400" height="560">
  <title>{name}</title>
  <ellipse cx="100" cy="264" rx="52" ry="11" fill="rgba(0,0,0,0.22)"/>
  <!-- Legs -->
  <rect x="64" y="176" width="32" height="84" rx="6" fill="{pants}" stroke="#111827" stroke-width="5"/>
  <rect x="104" y="176" width="32" height="84" rx="6" fill="{pants}" stroke="#111827" stroke-width="5"/>
  <!-- Arms -->
  <rect x="26" y="96" width="30" height="82" rx="6" fill="{shirt}" stroke="#111827" stroke-width="5"/>
  <rect x="144" y="96" width="30" height="82" rx="6" fill="{shirt}" stroke="#111827" stroke-width="5"/>
  <!-- Torso -->
  <rect x="60" y="92" width="80" height="86" rx="8" fill="{shirt}" stroke="#111827" stroke-width="5"/>
  <rect x="92" y="100" width="16" height="54" rx="3" fill="{accent}"/>
  <!-- Head -->
  <rect x="64" y="28" width="72" height="62" rx="12" fill="{skin}" stroke="#111827" stroke-width="5"/>
  <!-- Hair -->
  <path d="M60,44 L72,14 L96,26 L116,12 L140,34 L140,46 L60,46 Z" fill="{hair}" stroke="#111827" stroke-width="5" stroke-linejoin="round"/>
  {eyes}
  <path d="M84,74 Q100,84 116,74" fill="none" stroke="#111827" stroke-width="4.5" stroke-linecap="round"/>
</svg>'''


ASSETS = {
    'char_hero.svg': char_svg('Blocky Hero', '#F5CD89', '#2563EB', '#1E293B', '#3B2314', '#60A5FA'),
    'char_villain_boss.svg': char_svg('Villain Boss', '#CBD5E1', '#18181B', '#09090B', '#4C1D95', '#DC2626', '#FF2A42'),
    'char_sheriff.svg': char_svg('Town Sheriff', '#F5CD89', '#B45309', '#1E3A5F', '#451A03', '#FACC15'),
    'clock_tower.svg': '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 420" width="480" height="840">
  <title>Iconic Town Clock Tower</title>
  <rect x="52" y="340" width="136" height="68" fill="#C8BEB0" stroke="#1E293B" stroke-width="5"/>
  <rect x="96" y="358" width="48" height="50" fill="#5C3A21" stroke="#1E293B" stroke-width="4"/>
  <rect x="68" y="180" width="104" height="162" fill="#B59B7D" stroke="#1E293B" stroke-width="5"/>
  <rect x="56" y="100" width="128" height="84" fill="#B59B7D" stroke="#1E293B" stroke-width="5"/>
  <polygon points="44,102 120,16 196,102" fill="#2C4257" stroke="#1E293B" stroke-width="5" stroke-linejoin="round"/>
  <circle cx="120" cy="142" r="34" fill="#FFFBEB" stroke="#FACC15" stroke-width="6"/>
  <line x1="120" y1="142" x2="120" y2="116" stroke="#1E293B" stroke-width="5" stroke-linecap="round"/>
  <line x1="120" y1="142" x2="138" y2="148" stroke="#1E293B" stroke-width="5" stroke-linecap="round"/>
  <circle cx="120" cy="142" r="4" fill="#FACC15"/>
</svg>''',
    'suburban_house.svg': '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 260" width="600" height="520">
  <title>Suburban Block House</title>
  <rect x="20" y="232" width="260" height="16" fill="#7A828C" stroke="#1E293B" stroke-width="4"/>
  <rect x="42" y="112" width="216" height="122" fill="#F2E5D5" stroke="#1E293B" stroke-width="5"/>
  <rect x="200" y="34" width="28" height="56" fill="#A84838" stroke="#1E293B" stroke-width="4"/>
  <polygon points="24,114 150,26 276,114" fill="#9E3A32" stroke="#1E293B" stroke-width="5" stroke-linejoin="round"/>
  <rect x="126" y="162" width="48" height="72" fill="#6B4423" stroke="#1E293B" stroke-width="4"/>
  <circle cx="164" cy="200" r="4" fill="#FACC15"/>
  <rect x="64" y="142" width="44" height="44" fill="#FFE599" stroke="#1E293B" stroke-width="4"/>
  <rect x="192" y="142" width="44" height="44" fill="#FFE599" stroke="#1E293B" stroke-width="4"/>
</svg>''',
    'town_street_skyline.svg': '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 450" width="800" height="450">
  <title>In This Town Skyline</title>
  <defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#2D7DD2"/><stop offset="100%" stop-color="#DDF3FF"/></linearGradient></defs>
  <rect width="800" height="290" fill="url(#sky)"/>
  <circle cx="650" cy="80" r="36" fill="#FFF3B0"/>
  <polygon points="0,290 120,160 250,290 380,145 530,290 670,155 800,290" fill="#6B87A4"/>
  <rect x="355" y="110" width="90" height="180" fill="#B59B7D" stroke="#1E293B" stroke-width="4"/>
  <polygon points="342,110 400,40 458,110" fill="#2C4257" stroke="#1E293B" stroke-width="4"/>
  <circle cx="400" cy="155" r="24" fill="#FFFBEB" stroke="#FACC15" stroke-width="4"/>
  <rect x="60" y="190" width="130" height="100" fill="#F2E5D5" stroke="#1E293B" stroke-width="4"/>
  <polygon points="48,190 125,135 202,190" fill="#9E3A32" stroke="#1E293B" stroke-width="4"/>
  <rect x="600" y="180" width="140" height="110" fill="#DCEEFF" stroke="#1E293B" stroke-width="4"/>
  <polygon points="588,180 670,126 752,180" fill="#2C4257" stroke="#1E293B" stroke-width="4"/>
  <rect x="0" y="290" width="800" height="160" fill="#4CA652"/>
  <rect x="0" y="330" width="800" height="84" fill="#2C313A"/>
  <rect x="40" y="368" width="90" height="8" fill="#F6C945"/><rect x="220" y="368" width="90" height="8" fill="#F6C945"/>
  <rect x="400" y="368" width="90" height="8" fill="#F6C945"/><rect x="580" y="368" width="90" height="8" fill="#F6C945"/>
</svg>''',
    'spirit_sword.svg': '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 140 340" width="280" height="680">
  <title>Spirit Weapon Sword</title>
  <polygon points="70,14 92,64 88,236 52,236 48,64" fill="#CBD5E1" stroke="#0F172A" stroke-width="5"/>
  <polygon points="70,24 80,66 78,232 62,232 60,66" fill="#00E5FF"/>
  <rect x="28" y="234" width="84" height="18" rx="4" fill="#FACC15" stroke="#0F172A" stroke-width="4"/>
  <rect x="58" y="252" width="24" height="62" rx="4" fill="#1E293B" stroke="#0F172A" stroke-width="4"/>
  <circle cx="70" cy="318" r="12" fill="#FACC15" stroke="#0F172A" stroke-width="4"/>
</svg>''',
    'lightning_spear.svg': '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 140 380" width="280" height="760">
  <title>Dragon Storm Lightning Spear</title>
  <rect x="63" y="108" width="14" height="254" rx="4" fill="#6B4423" stroke="#111827" stroke-width="4"/>
  <rect x="54" y="100" width="32" height="16" rx="3" fill="#FACC15" stroke="#111827" stroke-width="4"/>
  <polygon points="70,10 96,102 44,102" fill="#38BDF8" stroke="#0F172A" stroke-width="5"/>
  <polyline points="42,74 58,48 48,46 68,18" fill="none" stroke="#FEF08A" stroke-width="4" stroke-linecap="round"/>
</svg>''',
    'stone_guardian.svg': '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 260 360" width="520" height="720">
  <title>City Guardian Stone Statue</title>
  <rect x="28" y="308" width="204" height="36" fill="#525B66" stroke="#1E293B" stroke-width="5"/>
  <rect x="74" y="210" width="44" height="98" fill="#8C949E" stroke="#1E293B" stroke-width="5"/>
  <rect x="142" y="210" width="44" height="98" fill="#8C949E" stroke="#1E293B" stroke-width="5"/>
  <rect x="58" y="104" width="144" height="110" rx="6" fill="#94A3B8" stroke="#1E293B" stroke-width="5"/>
  <rect x="114" y="138" width="32" height="32" fill="#38BDF8" stroke="#0F172A" stroke-width="3"/>
  <rect x="86" y="32" width="88" height="74" rx="8" fill="#94A3B8" stroke="#1E293B" stroke-width="5"/>
  <rect x="102" y="58" width="20" height="10" fill="#38BDF8"/>
  <rect x="138" y="58" width="20" height="10" fill="#38BDF8"/>
</svg>''',
    'mountains_sunset.svg': '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 450" width="800" height="450">
  <title>Golden Sunset Mountains</title>
  <defs><linearGradient id="gs" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#28235C"/><stop offset="55%" stop-color="#A84B6E"/><stop offset="100%" stop-color="#FF9E53"/></linearGradient></defs>
  <rect width="800" height="450" fill="url(#gs)"/>
  <circle cx="400" cy="260" r="78" fill="#FFD17A"/>
  <polygon points="0,450 140,180 290,340 440,150 610,330 730,195 800,450" fill="#4A2B52"/>
  <polygon points="0,450 110,270 240,450 380,255 540,450 680,280 800,450" fill="#2B1833"/>
</svg>''',
}

for fname, svg in ASSETS.items():
    (OUT / fname).write_text(svg)
print(f'Exported {len(ASSETS)} standalone SVG 2D assets to {OUT}')
