"""Rebuild the standalone canvas from the project page: python tools/build_canvas.py."""
from pathlib import Path
from html import escape
from bs4 import BeautifulSoup
import re

ROOT = Path(__file__).resolve().parents[1]
BETA = ROOT / 'beta'
doc = BeautifulSoup((ROOT / 'index.html').read_text(encoding='utf-8'), 'html.parser')


def one(selector):
    result = doc.select_one(selector)
    if result is None:
        raise ValueError(f'Missing {selector} in index.html')
    return result


def text(selector):
    return escape(one(selector).get_text(' ', strip=True))


def photo(selector):
    src = one(selector + ' source')['srcset']
    if not (ROOT / src).is_file():
        raise FileNotFoundError(src)
    alt = escape(one(selector + ' img')['alt'])
    return f'<img draggable="false" src="../{src}" alt="{alt}">'


def controls(key, names, active=0):
    buttons = ''.join(
        f'<button data-choice="{key}" data-index="{i}" aria-pressed="{str(active == i).lower()}">{name}</button>'
        for i, name in enumerate(names))
    return f'<div class="choices" role="group" aria-label="Select {key}">{buttons}</div>'


def panes(key, pages, active=0):
    return ''.join(f'<div data-pane="{key}" data-index="{i}"{"" if i == active else " hidden"}>{page}</div>'
                   for i, page in enumerate(pages))


def node(key, number, label, content):
    return f'''<article class="node" id="node-{key}" data-key="{key}" data-name="{label}">
      <button class="node-title" data-read="{key}"><span>{number:02}</span>{label}<i aria-hidden="true">↗</i></button>
      {content}
    </article>'''


def links():
    anchors = []
    for a in doc.select('.project-links a'):
        href = a['href']
        if href.startswith('assets/'):
            href = '../' + href
        anchors.append(f'<a href="{escape(href)}" target="_blank" rel="noopener">{a.get_text(strip=True)} ↗</a>')
    return ''.join(anchors)


def candidates():
    # Plan view of just the four filtered objects. Relations are quoted from the trace.
    points = {}
    for obj in doc.select('.trace-objects span'):
        xyz = re.search(r'\((.*?)\)', obj.get_text()).group(1)
        points[obj.b.get_text(strip=True)] = tuple(map(float, xyz.split(',')))
    vases = [k for k in points if k.startswith('Vase')]
    if len(vases) != 2 or len(points) != 4:
        raise ValueError('Expected the vase and computer example')
    left = min(x for x,y,z in points.values())
    top = max(y for x,y,z in points.values())
    projected = {k: ((x-left)*66+58, (top-y)*64+37) for k,(x,y,z) in points.items()}
    icons = []
    for label, (x,y) in projected.items():
        if label in vases:
            n = vases.index(label)
            icons.append(f'''<button data-choice="vase" data-index="{n}" aria-pressed="{str(n==0).lower()}"
              style="left:{x/4.8:.3f}%;top:{y/2.55:.3f}%">
              <svg viewBox="0 0 46 45" aria-hidden="true"><path d="M14 4Q23 2 32 4L29 12C29 19 41 23 39 31Q38 37 31 41H15Q8 37 7 31C5 23 17 19 17 12Z"/>
              <path d="M10 24Q23 30 36 24M15 7H31"/></svg><b>{label}</b></button>''')
        else:
            icons.append(f'''<span class="computer" style="left:{x/4.8:.3f}%;top:{y/2.55:.3f}%">
              <svg viewBox="0 0 46 45" aria-hidden="true"><rect x="3" y="5" width="40" height="28" rx="3"/>
              <path d="M3 27H43M23 33V40M13 40H33"/></svg><b>{label}</b></span>''')
    states = []
    for label in vases:
        values = [str(li) for li in doc.select('.trace-relations li') if li.get_text(strip=True).startswith(label+' ')]
        if len(values) != 2:
            raise ValueError('Expected two relation checks for '+label)
        states.append('<ul class="trace-relations">'+''.join(values)+'</ul>')
    return f'''<div class="vase-demo"><p class="query">{text('.trace-prompt strong')}</p>
      <div class="plan" role="group" aria-label="Filtered objects in the x–y plane. Choose a vase.">
        {''.join(icons)}<span class="pick">Select a vase</span><small>x–y plane</small>
      </div>
      <div class="verdict" aria-live="polite">{panes('vase',states)}</div></div>'''


def curriculum_cards():
    # The examples follow the three tasks in the paper's curriculum figure.
    examples = [
        ('What is this object?',
         'The model learns to recognize, locate and describe a desk by matching its 3D features to language.'),
        ('Which desk is next to the sofa?',
         'Supervised fine-tuning on verified program traces teaches the model to find the desks and the sofa before checking which pair is adjacent.'),
        ('Where could I take a rest?',
         'The model must infer that a sofa is a place to rest. When step-by-step labels are unavailable, training rewards accurate localization and structured reasoning.'),
    ]
    stages = doc.select('#method .stage-grid article')
    cards = []
    for i, (stage, (query, explanation)) in enumerate(zip(stages, examples, strict=True), 1):
        cards.append(f'''<article class="stage-card step-{i}" data-stage="{i}">
          <svg class="stage-scene" viewBox="0 0 180 130" aria-hidden="true">
            <use href="#scene-{i}"></use>
          </svg>
          <div>
            <h3><span>{stage.span.get_text(strip=True)}</span>{stage.h3.get_text(strip=True)}</h3>
            <p class="instruction">“{query}”</p>
            <p>{explanation}</p>
          </div>
        </article>''')
    return ''.join(cards)


def curriculum_node(figure):
    zones = ''.join(
        f'<button class="stage-hit step-{i}" data-stage="{i}" aria-label="Explore stage {i}: {stage.get_text(strip=True)}"></button>'
        for i, stage in enumerate(doc.select('#method .stage-grid h3'), 1))
    return f'''<article class="node" id="node-method" data-key="method" data-name="Training curriculum">
      <div class="method-head">
        <button class="node-title" data-read="method"><span>02</span>Training curriculum<i aria-hidden="true">↗</i></button>
        <button id="expand-stages" aria-controls="stage-branch" aria-expanded="false">
          <svg viewBox="0 0 20 20" aria-hidden="true"><path d="M2 10h14M7 10V4h9M7 10v6h9"/>
            <circle cx="16" cy="4" r="1.5"/><circle cx="16" cy="10" r="1.5"/><circle cx="16" cy="16" r="1.5"/></svg>
          <span>Explore stages</span>
        </button>
      </div>
      <div class="method-figure">{figure}{zones}</div>
    </article>'''


def benchmark(show_output=False):
    rows = doc.select('#results tbody tr')
    panels = []
    for index, metric in enumerate(('Acc', 'F1')):
        lines = []
        for row in rows:
            cells = [escape(c.get_text(strip=True)) for c in row.select('td')]
            name = cells[0]
            if show_output:
                name += '<small>Output · '+cells[1]+'</small>'
            lo, hi = cells[2+index*2:4+index*2]
            style = ' '.join(row.get('class', []))
            lines.append(f'<tr class="{style}"><th scope="row">{name}</th><td>{lo}</td><td>{hi}</td></tr>')
        panels.append(f'''<table><thead><tr><th>Method</th><th>{metric}@0.25</th><th>{metric}@0.5</th></tr></thead>
          <tbody>{''.join(lines)}</tbody></table>''')
    return controls('benchmark',['ScanRefer','Multi3DRefer']) + panes('benchmark',panels)


def modules():
    rows = [[cell.get_text(strip=True) for cell in row.select('td')]
            for row in doc.select('.module-chart-fallback tbody tr')]
    short = ('Self','Opus plan','SegDINO3D','Modular enhancement','Oracle')
    panels = []
    for i, metric in enumerate(('Acc@0.25', 'F1@0.25'), start=1):
        bars = []
        for name, row in zip(short,rows,strict=True):
            score = float(row[i])
            if not 56 <= score <= 62:
                raise ValueError('Score outside the displayed chart scale')
            bars.append(f'''<div class="bar" title="{escape(row[0])}">
              <span>{name}</span><div><i style="width:{(score-56)*100/6:.3f}%"></i></div><b>{score:g}</b></div>''')
        panels.append(f'''<div class="bars" aria-label="{metric}">
          <div class="scale-label">{metric}</div>{''.join(bars)}
          <div class="axis"><span>56</span><span>58</span><span>60</span><span>62</span></div></div>''')
    return controls('dataset',['ScanRefer','Multi3DRefer']) + panes('dataset',panels)


def build():
    head = one('head')
    head.title.string = 'APEIRIA · Research canvas'
    for link in head.select('link'):
        link['href'] = '../'+link['href']
    head.append(doc.new_tag('link',rel='stylesheet',href='canvas.css'))
    head.append(doc.new_tag('meta',attrs={'name':'robots','content':'noindex'}))
    header = one('.site-header')
    header.select_one('.brand img')['src'] = '../assets/icon-192.png'
    header.select_one('.brand').attrs.update(id='home',href='#',**{'aria-label':'Fit APEIRIA canvas'})
    header.select_one('.site-nav').replace_with(BeautifulSoup(
        '<nav class="resource-nav" aria-label="Paper resources">'+links()+'</nav>', 'html.parser'))
    switch = header.select_one('.reading-mode')
    switch.clear()
    switch.append(BeautifulSoup('<a class="regular" href="../">Page</a><span aria-current="page">Canvas <small>Beta</small></span>','html.parser'))
    authors = ' '.join(str(a) for a in doc.select('.authors a'))
    title = text('h1').replace('Neuro-Symbolic','<span>Neuro-Symbolic</span>').replace('3D Multi-modal LLMs','<span>3D Multi-modal LLMs</span>')
    institution = escape(one('.affiliation').get_text(strip=True).lstrip('1'))
    home = f'''<article class="node cover" id="node-abstract" data-key="abstract" data-name="Abstract">
      <div class="conference">{text('.venue')}</div>
      <h1>APEIRIA</h1><p>{title}</p>
      <div class="byline">{authors}</div><div class="institute">{institution}</div>
      <div class="actions"><button data-read="abstract">Abstract ↗</button><button data-read="bibtex">BibTeX</button></div>
    </article>'''
    images = [photo('#'+slide['id']) for slide in doc.select('[data-teaser-slide]')]
    titles = [' '.join(b.stripped_strings).split(' ',1)[1] for b in doc.select('[data-teaser-index]')]
    teaser = controls('approach',titles,2)+panes('approach',images,2)
    method = photo('#method .figure-panel')
    # Use idiomatic English for the spatial predicates without changing any labels.
    for label in one('#trace').find_all(string=re.compile(r'\b(left|right) to\b')):
        label.replace_with(label.replace('left to ', 'to the left of ').replace('right to', 'to the right of'))
    demo = candidates()
    chart = modules()
    cards = [
        home,
        node('motivation',1,'Three approaches to 3D reasoning',teaser),
        curriculum_node(method),
        node('trace',3,'Reasoning trace',demo),
        node('results',4,'Benchmark results',benchmark()+'<button class="open" data-read="results">All results →</button>'),
        node('modules',5,'Modular enhancement',chart+
             '<p class="enhancement-note">Claude 4.5 Opus plans + SegDINO3D object labels</p>')
    ]
    trace = f'''<div class="trace-detail">{demo}<div>{one('#trace .prose > p')}{one('.trace-steps')}</div></div>'''
    reader = {
        'abstract':('Abstract', str(one('#abstract .prose'))+'<div class="article-links">'+links()+'</div>'),
        'motivation':(text('#teaser-title'),teaser),
        'method':('Training curriculum', '<div class="stage-list">'+curriculum_cards()+'</div>'+method),
        'trace':('Reasoning trace', trace),
        'results':('ScanRefer and Multi3DRefer',str(one('#results .section-heading p'))+
                   str(one('#results .table-wrap'))+'<div class="compact-table">'+benchmark(show_output=True)+'</div>'),
        'modules':('Modular enhancement',str(one('.modular-copy'))+'<div class="detail-chart">'+chart+str(one('.module-chart-fallback'))+'</div>'),
        'bibtex':('BibTeX',str(one('.bib-card')))
    }
    pages=''.join(f'<section id="read-{key}" hidden><h2>{title}</h2>{body}</section>' for key,(title,body) in reader.items())
    html=f'''<!DOCTYPE html>
<html lang="en" data-theme="light">
{head}
<body>
{header}
{(BETA/'curriculum.svg').read_text(encoding='utf-8')}
<main id="map" tabindex="0" aria-label="APEIRIA research canvas" aria-describedby="hint">
  <div id="world">
    <svg class="connections" width="2040" height="1010" viewBox="0 0 2040 1010" aria-hidden="true">
      <defs><marker id="arrow" viewBox="0 0 12 12" refX="9" refY="6" markerWidth="7" markerHeight="7" orient="auto"><path d="M2 1L9 6L2 11"/></marker></defs>
      <g id="paths"></g>
      <g id="stage-paths"></g>
    </svg>
    {''.join(cards)}
    <aside id="stage-branch" class="stage-list" aria-label="Training stages" hidden></aside>
  </div>
</main>
<div class="hud">
  <div class="route">
    <button id="previous" aria-label="Previous section" title="Previous section (←)">←</button>
    <select id="jump" aria-label="Go to section"><option value="all">Overview</option></select>
    <button id="next" aria-label="Next section" title="Next section (→)">→</button>
  </div>
  <span id="hint">Drag to pan &nbsp;·&nbsp; Ctrl + scroll to zoom &nbsp;·&nbsp; Click to read</span>
  <div class="scale">
    <button id="minus" aria-label="Zoom out">−</button><button id="percent" title="Reset zoom to 100%">100%</button><button id="plus" aria-label="Zoom in">+</button>
    <button id="fit" title="Fit canvas (0)" aria-label="Fit canvas"><svg width="18" height="18" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.7"><path d="M2 8V2H8M12 2H18V8M18 12V18H12M8 18H2V12"/></svg></button>
  </div>
</div>
<dialog id="reader" aria-label="Reading view">
  <div class="reader-bar"><button id="return">← Canvas</button><span></span><button id="close" aria-label="Close reading view">×</button></div>
  <div class="pages">{pages}</div>
  <footer><button id="prev-page"></button><button id="next-page"></button></footer>
</dialog>
<dialog id="lightbox" aria-label="Enlarged illustration"><button aria-label="Close illustration">×</button><img alt=""></dialog>
<noscript><a href="../">Read the project page</a></noscript>
<script src="../script.js"></script>
<script src="canvas.js"></script>
</body></html>
'''
    BETA.mkdir(exist_ok=True)
    (BETA/'index.html').write_text(html,encoding='utf-8')


if __name__ == '__main__':
    build()
