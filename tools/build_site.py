"""Build the full-bleed 8K Arcade page from the generated art + hotspots."""
import json, shutil, sys, os

ART, SITE = sys.argv[1], sys.argv[2]
os.makedirs(f'{SITE}/img', exist_ok=True)
for f in ('arcade_a.png', 'arcade_b.png'):
    shutil.copy(f'{ART}/{f}', f'{SITE}/img/{f}')
hs = json.load(open(f'{ART}/hotspots.json'))

links = []
for h in hs:
    poly = ', '.join(f'{x}% {y}%' for x, y in h['poly'])
    ext = '' if h['url'].startswith('mailto:') else ' target="_blank" rel="noopener"'
    label = 'Email 8K Arcade' if h['name'] == 'Contact' else f'Play {h["name"]}'
    links.append(f'    <a class="hs" href="{h["url"]}"{ext} aria-label="{label}" style="clip-path: polygon({poly})"></a>')

page = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>8K Arcade — 80s Kids Gaming</title>
<meta name="description" content="8K Arcade: original retro games made by an 80s kid. Walk up to a cabinet and play free in your browser.">
<meta name="theme-color" content="#0f141c">
<link rel="preload" as="image" href="img/arcade_a.png">
<style>
  html, body {{ margin: 0; height: 100%; background: #0f141c; }}
  .sr-only {{ position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }}
  .wrap {{ position: fixed; inset: 0; overflow: hidden; display: grid; place-items: center; }}
  .stage {{ position: relative; width: min(100vw, 177.78vh); aspect-ratio: 16 / 9; }}
  .stage img {{ position: absolute; inset: 0; width: 100%; height: 100%; image-rendering: pixelated; image-rendering: crisp-edges; user-select: none; -webkit-user-drag: none; }}
  .stage .b {{ animation: flick 1.2s steps(1, end) infinite; }}
  @keyframes flick {{ 0% {{ opacity: 0; }} 50% {{ opacity: 1; }} }}
  .hs {{ position: absolute; inset: 0; display: block; }}
  .hs:hover {{ background: rgba(242, 228, 201, 0.16); }}
  .hs:focus-visible {{ outline: none; background: rgba(242, 228, 201, 0.3); }}
  /* phones held upright: full-height panorama you swipe across */
  @media (max-aspect-ratio: 1/1) {{
    .wrap {{ display: block; overflow-x: auto; overflow-y: hidden; -webkit-overflow-scrolling: touch; scrollbar-width: none; }}
    .wrap::-webkit-scrollbar {{ display: none; }}
    .stage {{ width: auto; height: 100%; }}
  }}
  @media (prefers-reduced-motion: reduce) {{ .stage .b {{ animation: none; opacity: 0; }} }}
</style>
</head>
<body>
<h1 class="sr-only">8K Arcade — 80s Kids Gaming. Original retro games, free to play in your browser.</h1>
<div class="wrap" id="wrap">
  <main class="stage" aria-label="The 8K Arcade game room">
    <img class="a" src="img/arcade_a.png" alt="A pixel-art arcade at night: a neon 8K ARCADE sign over five arcade cabinets (Falling Eggs, Vox Runner, Dead On, Ash Ring coming soon, Ripline Racer), a prize counter, and posters." width="480" height="270">
    <img class="b" src="img/arcade_b.png" alt="" aria-hidden="true" width="480" height="270">
{chr(10).join(links)}
  </main>
</div>
<script>
  // on an upright phone, start the panorama centred on the cabinets
  const w = document.getElementById('wrap');
  if (w.scrollWidth > w.clientWidth) w.scrollLeft = (w.scrollWidth - w.clientWidth) * 0.5;
</script>
</body>
</html>
'''
open(f'{SITE}/index.html', 'w').write(page)
print('built', len(hs), 'hotspots')
