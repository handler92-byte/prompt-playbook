#!/usr/bin/env python
"""build_dashboard.py - render the playbook dashboard from playbook.json + results.json.

    python build_dashboard.py <playbook-dir> [--out <file.html>]

Standard library only. Produces one self-contained HTML file with the data
embedded, so it opens from disk with no server and no network.
"""

import argparse
import difflib
import html
import json
import os
import sys

ENC = "utf-8"
HERE = os.path.dirname(os.path.abspath(__file__))


def load(path, default=None):
    if not os.path.exists(path):
        if default is None:
            sys.exit("missing file: %s" % path)
        return default
    with open(path, "r", encoding=ENC) as fh:
        return json.load(fh)


def build_diffs(pb, d):
    """Line-level diff of each version against the one before it."""
    pdir = os.path.join(d, pb.get("prompt_dir", "prompts"))
    texts, diffs = {}, {}
    for v in pb["versions"]:
        p = os.path.join(pdir, v["file"])
        texts[v["id"]] = open(p, encoding=ENC).read().splitlines() if os.path.exists(p) else []
    prev = None
    for v in pb["versions"]:
        cur = v["id"]
        if prev is None:
            diffs[cur] = []
        else:
            rows = []
            sm = difflib.SequenceMatcher(None, texts[prev], texts[cur])
            for tag, i1, i2, j1, j2 in sm.get_opcodes():
                if tag == "equal":
                    continue
                rows.append({
                    "tag": tag,
                    "old": texts[prev][i1:i2],
                    "new": texts[cur][j1:j2],
                })
            diffs[cur] = rows
        prev = cur
    return texts, diffs


TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<style>
  :root{
    --paper:#faf9f5; --card:#f2f0e9; --card-2:#e9e6dc; --line:#ddd9cc;
    --ink:#1f1d1a; --ink-2:#55514a; --ink-3:#817c72;
    --terra:#c05f3c; --terra-soft:#f0ded5;
    --pass:#b8c9a4; --pass-ink:#38492a;
    --fail:#dd9b86; --fail-ink:#6d2d19;
    --part:#e3d7a8; --part-ink:#564a1c;
    --err:#8a8176;
    --serif:"Iowan Old Style","Palatino Linotype",Palatino,Georgia,"Times New Roman",serif;
    --sans:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
    --mono:ui-monospace,"SF Mono","Cascadia Mono","Roboto Mono",Menlo,Consolas,monospace;
  }
  *{box-sizing:border-box}
  body{margin:0;background:var(--paper);color:var(--ink);font-family:var(--sans);font-size:15px;line-height:1.55}
  .bar{display:flex;align-items:center;gap:1rem;padding:.75rem 1.4rem;border-bottom:1px solid var(--line);background:var(--paper);position:sticky;top:0;z-index:10;flex-wrap:wrap}
  .brand{display:flex;align-items:center;gap:.5rem;font-weight:600;font-size:.95rem}
  .dot{width:9px;height:9px;border-radius:50%;background:var(--terra);flex:none}
  .tabs{display:flex;gap:.25rem;margin:0 auto}
  .tab{border:0;background:none;font:inherit;font-size:.9rem;color:var(--ink-2);padding:.35rem .95rem;border-radius:999px;cursor:pointer}
  .tab[aria-selected=true]{background:#fff;color:var(--ink);box-shadow:0 1px 2px rgba(0,0,0,.08);font-weight:550}
  .tab[disabled]{color:#bfbab0;cursor:default}
  .meta{display:flex;align-items:center;gap:.7rem;font-size:.8rem;color:var(--ink-3)}
  .chip{border:1px solid var(--line);border-radius:999px;padding:.12rem .6rem;font-family:var(--mono);font-size:.74rem;background:#fff}
  .live{display:inline-flex;align-items:center;gap:.35rem;font-family:var(--mono);font-size:.72rem;letter-spacing:.06em}
  .live .dot{width:7px;height:7px}
  .live.on{color:var(--terra)} .live.off{color:var(--ink-3)}
  .live.off .dot{background:var(--ink-3)}
  main{max-width:68rem;margin:0 auto;padding:1.8rem 1.4rem 4rem}
  h1{font-family:var(--serif);font-size:1.85rem;font-weight:600;margin:0;letter-spacing:-.01em;display:flex;align-items:center;gap:.65rem;flex-wrap:wrap}
  .vpill{font-family:var(--mono);font-size:.78rem;background:var(--terra);color:#fff;border-radius:999px;padding:.16rem .62rem;letter-spacing:.02em}
  .vpill.mute{background:var(--card-2);color:var(--ink-3)}
  .sub{color:var(--ink-3);font-size:.84rem;font-family:var(--mono);margin:.45rem 0 1.5rem}
  .panel{display:none} .panel.on{display:block}
  .grid{background:var(--card);border-radius:14px;padding:1.1rem 1.2rem 1.4rem;overflow-x:auto}
  table{border-collapse:separate;border-spacing:9px 7px;width:100%}
  th{font-family:var(--serif);font-weight:600;font-size:1.02rem;padding-bottom:.1rem;white-space:nowrap}
  th small{display:block;font-family:var(--mono);font-size:.7rem;color:var(--ink-3);font-weight:400;letter-spacing:.03em;margin-top:.1rem}
  td.rowhead{width:3rem}
  .rp{display:inline-block;font-family:var(--mono);font-size:.76rem;background:var(--terra);color:#fff;border-radius:999px;padding:.2rem .6rem}
  .rp.future{background:var(--card-2);color:var(--ink-3)}
  .cell{border-radius:11px;text-align:center;padding:.5rem .3rem;min-width:7.2rem;background:#efece4}
  .cell .k{font-family:var(--mono);font-weight:700;font-size:1.02rem}
  .cell .k span{font-weight:400;font-size:.76rem;color:var(--ink-3)}
  .cell .marks{font-family:var(--mono);font-size:.68rem;letter-spacing:.14em;margin-top:.1rem;opacity:.85}
  .cell.pass{background:var(--pass);color:var(--pass-ink)} .cell.pass .k span{color:var(--pass-ink);opacity:.7}
  .cell.fail{background:var(--fail);color:var(--fail-ink)} .cell.fail .k span{color:var(--fail-ink);opacity:.7}
  .cell.part{background:var(--part);color:var(--part-ink)} .cell.part .k span{color:var(--part-ink);opacity:.7}
  .cell.empty{background:#efece4;color:var(--ink-3)}
  .cell.err{background:#efece4;border:1px dashed var(--err);color:var(--err)}
  .cell .delta{font-family:var(--mono);font-size:.68rem;display:block;margin-top:.12rem}
  .legend{display:flex;gap:1.1rem;flex-wrap:wrap;font-size:.76rem;color:var(--ink-3);margin-top:1rem;font-family:var(--mono)}
  .legend i{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:.3rem;vertical-align:-1px}
  .nav{display:flex;align-items:center;gap:.5rem;margin-bottom:1.1rem}
  .nav button{border:1px solid var(--line);background:#fff;border-radius:8px;width:30px;height:30px;font:inherit;cursor:pointer;color:var(--ink-2)}
  .nav button:disabled{opacity:.4;cursor:default}
  .cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(15rem,1fr));gap:.9rem;margin:1.2rem 0}
  .c{background:var(--card);border-radius:12px;padding:1rem 1.1rem}
  .c h4{margin:0 0 .5rem;font-family:var(--serif);font-size:1.05rem;font-weight:600}
  .c p{margin:0;font-size:.88rem;color:var(--ink-2)}
  .c.bp{background:var(--terra);color:#fff} .c.bp p{color:#fff;opacity:.95}
  .diff{background:var(--card);border-radius:12px;padding:1rem 1.1rem;margin-top:1.1rem}
  .diff h4{margin:0 0 .7rem;font-size:.76rem;letter-spacing:.09em;text-transform:uppercase;color:var(--ink-3);font-weight:600}
  .hunk{display:grid;grid-template-columns:1fr 1fr;gap:.7rem;margin-bottom:.7rem}
  .side{font-family:var(--mono);font-size:.76rem;line-height:1.5;border-radius:8px;padding:.6rem .7rem;white-space:pre-wrap;word-break:break-word;min-height:1.5rem}
  .side.del{background:#f7e2da;color:#7a3420;text-decoration:line-through;text-decoration-color:rgba(122,52,32,.45)}
  .side.add{background:#e2ecd8;color:#35482a}
  .side.none{background:#efece4;background-image:repeating-linear-gradient(45deg,transparent,transparent 5px,rgba(0,0,0,.03) 5px,rgba(0,0,0,.03) 10px)}
  .src{background:var(--card);border-radius:12px;padding:1rem 1.1rem;margin-top:1.1rem}
  .src pre{font-family:var(--mono);font-size:.76rem;line-height:1.55;margin:0;white-space:pre-wrap;word-break:break-word;max-height:26rem;overflow:auto}
  .note{font-size:.84rem;color:var(--ink-3);margin-top:1.2rem}
  .empty-state{background:var(--card);border-radius:12px;padding:2rem;text-align:center;color:var(--ink-3)}
  @media (max-width:640px){ .hunk{grid-template-columns:1fr} .tabs{order:3;width:100%;margin:.4rem 0 0} }
</style>
</head>
<body>
<div class="bar">
  <div class="brand"><span class="dot"></span><span id="brand"></span></div>
  <div class="tabs" role="tablist">
    <button class="tab" role="tab" data-p="evals" aria-selected="true">Evals</button>
    <button class="tab" role="tab" data-p="prompt" aria-selected="false">Prompt</button>
    <button class="tab" role="tab" data-p="held" aria-selected="false">Held-out</button>
  </div>
  <div class="meta">
    <span class="chip" id="nchip"></span>
    <span class="live" id="livechip"><span class="dot"></span><span id="livetxt"></span></span>
  </div>
</div>

<main>
  <section class="panel on" id="p-evals"></section>
  <section class="panel" id="p-prompt"></section>
  <section class="panel" id="p-held"></section>
</main>

<script id="data" type="application/json">__DATA__</script>
<script>
const D = JSON.parse(document.getElementById('data').textContent);
const esc = s => String(s==null?'':s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));

document.getElementById('brand').textContent = D.name;
document.getElementById('nchip').textContent = 'n ' + D.n;
const live = D.meta && D.meta.live;
const lc = document.getElementById('livechip');
lc.className = 'live ' + (live ? 'on' : 'off');
document.getElementById('livetxt').textContent = live ? 'LIVE' : 'CACHED';

function cell(c, prev){
  if(!c) return '<td class="cell empty">&mdash;</td>';
  const errs = (c.errors||[]).length;
  const ran = c.ran===undefined ? (c.marks||[]).length : c.ran;
  if(errs && ran===0){
    return '<td class="cell err" title="'+esc(c.errors[0])+'">ERROR<span class="delta">'+errs+' failed to run</span></td>';
  }
  const k = c.pass, n = c.n;
  const cls = k===n ? 'pass' : (k===0 ? 'fail' : 'part');
  const marks = (c.marks||[]).map(m=>m?'✓':'✗').join('');
  let delta = '';
  if(prev && typeof prev.pass === 'number' && prev.pass !== k){
    const d = k - prev.pass;
    delta = '<span class="delta">'+(d>0?'↑ +':'↓ ')+d+'</span>';
  }
  const warn = errs ? '<span class="delta">'+errs+' errored</span>' : '';
  return '<td class="cell '+cls+'"><span class="k">'+k+'<span>/'+n+'</span></span>'
       + '<div class="marks">'+marks+'</div>'+delta+warn+'</td>';
}

function renderGrid(setKey, tests, title){
  const res = D.results[setKey] || {};
  const done = D.versions.filter(v=>res[v.id]);
  const latest = done.length ? done[done.length-1].id : null;
  if(!done.length){
    return '<h1>'+esc(title)+' <span class="vpill mute">no runs</span></h1>'
      + '<p class="sub">'+tests.length+' tests · n='+D.n+' · '+esc(D.model)+'</p>'
      + '<div class="empty-state">Nothing recorded yet. Run <code>run_evals.py</code> '
      + 'with <code>--selftest</code> first, then a version.</div>';
  }
  let h = '<h1>'+esc(title)+' <span class="vpill">'+esc(latest)+'</span></h1>'
        + '<p class="sub">'+tests.length+' tests · n='+D.n+' · '+esc(D.model)
        + (D.meta && D.meta.last_run ? ' · last run '+esc(D.meta.last_run) : '')+'</p>';
  h += '<div class="grid"><table><thead><tr><th></th>';
  tests.forEach((t,i)=>{ h += '<th>test '+(i+1)+'<small>'+esc(t.name)+'</small></th>'; });
  h += '</tr></thead><tbody>';
  D.versions.forEach((v,vi)=>{
    const row = res[v.id];
    h += '<tr><td class="rowhead"><span class="rp'+(row?'':' future')+'">'+esc(v.id)+'</span></td>';
    tests.forEach(t=>{
      const prevRow = vi>0 ? res[D.versions[vi-1].id] : null;
      h += cell(row ? row[t.id] : null, prevRow ? prevRow[t.id] : null);
    });
    h += '</tr>';
  });
  h += '</tbody></table>'
     + '<div class="legend">'
     + '<span><i style="background:var(--pass)"></i>all pass</span>'
     + '<span><i style="background:var(--part)"></i>partial</span>'
     + '<span><i style="background:var(--fail)"></i>none pass</span>'
     + '<span><i style="background:#efece4;border:1px dashed var(--err)"></i>errored — not a failure</span>'
     + '</div></div>';
  const regressions = [];
  D.versions.forEach((v,vi)=>{
    if(vi===0 || !res[v.id] || !res[D.versions[vi-1].id]) return;
    tests.forEach(t=>{
      const a = res[D.versions[vi-1].id][t.id], b = res[v.id][t.id];
      if(a && b && b.pass < a.pass) regressions.push(v.id+' — '+t.name+': '+a.pass+'→'+b.pass);
    });
  });
  if(regressions.length){
    h += '<p class="note"><strong>Regressions on untouched columns:</strong> '
       + esc(regressions.join(' · ')) + '. This is why the control case and the '
       + 'full re-run exist.</p>';
  }
  return h;
}

let vi = 0;
function renderPrompt(){
  const v = D.versions[vi];
  let h = '<div class="nav">'
    + '<button id="pv" '+(vi===0?'disabled':'')+'>‹</button>'
    + '<span class="vpill">'+esc(v.id)+'</span>'
    + '<button id="nx" '+(vi===D.versions.length-1?'disabled':'')+'>›</button>'
    + '<span class="chip" style="margin-left:auto">'+esc(v.file)+'</span></div>';
  h += '<h1>'+esc(v.title)+'</h1><p class="sub">'+esc(v.subtitle||'')+'</p>';
  if(v.change){
    h += '<div class="cards">'
      + '<div class="c"><h4>Cause</h4><p>'+esc(v.change.cause)+'</p></div>'
      + '<div class="c"><h4>Change</h4><p>'+esc(v.change.summary)+'</p></div>'
      + '<div class="c bp"><h4>Best practice</h4><p>'+esc(v.change.best_practice)+'</p></div>'
      + '</div>';
  }
  const hunks = D.diffs[v.id] || [];
  if(hunks.length){
    h += '<div class="diff"><h4>'+hunks.length+' change'+(hunks.length>1?'s':'')
       + ' · '+esc(D.versions[vi-1].id)+' → '+esc(v.id)+'</h4>';
    hunks.forEach(k=>{
      h += '<div class="hunk">'
        + '<div class="side '+(k.old.length?'del':'none')+'">'+esc(k.old.join('\n'))+'</div>'
        + '<div class="side '+(k.new.length?'add':'none')+'">'+esc(k.new.join('\n'))+'</div>'
        + '</div>';
    });
    h += '</div>';
  }
  const txt = D.texts[v.id];
  if(txt && txt.length){
    h += '<div class="src"><h4 style="margin:0 0 .6rem;font-size:.76rem;letter-spacing:.09em;'
      + 'text-transform:uppercase;color:var(--ink-3)">'+txt.length+' lines</h4>'
      + '<pre>'+esc(txt.join('\n'))+'</pre></div>';
  }
  document.getElementById('p-prompt').innerHTML = h;
  const pv=document.getElementById('pv'), nx=document.getElementById('nx');
  if(pv) pv.onclick=()=>{ if(vi>0){vi--;renderPrompt();} };
  if(nx) nx.onclick=()=>{ if(vi<D.versions.length-1){vi++;renderPrompt();} };
}

document.getElementById('p-evals').innerHTML = renderGrid('training', D.tests, 'Training set');
document.getElementById('p-held').innerHTML  = renderGrid('held_out', D.held_out||[], 'Held-out set');
renderPrompt();

document.querySelectorAll('.tab').forEach(b=>{
  b.onclick = () => {
    document.querySelectorAll('.tab').forEach(x=>x.setAttribute('aria-selected', x===b));
    document.querySelectorAll('.panel').forEach(p=>p.classList.remove('on'));
    document.getElementById('p-'+b.dataset.p).classList.add('on');
  };
});
document.addEventListener('keydown', e=>{
  if(document.getElementById('p-prompt').classList.contains('on')){
    if(e.key==='ArrowLeft' && vi>0){ vi--; renderPrompt(); }
    if(e.key==='ArrowRight' && vi<D.versions.length-1){ vi++; renderPrompt(); }
  }
});
</script>
</body>
</html>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("playbook_dir")
    ap.add_argument("--out")
    args = ap.parse_args()

    d = os.path.abspath(args.playbook_dir)
    pb = load(os.path.join(d, "playbook.json"))
    res = load(os.path.join(d, "results.json"),
               {"meta": {"live": False}, "training": {}, "held_out": {}})
    texts, diffs = build_diffs(pb, d)

    data = {
        "name": pb.get("name", "prompt playbook"),
        "model": pb.get("model", ""),
        "n": pb.get("n", 6),
        "versions": pb["versions"],
        "tests": pb["tests"],
        "held_out": pb.get("held_out", []),
        "results": {"training": res.get("training", {}),
                    "held_out": res.get("held_out", {})},
        "meta": res.get("meta", {"live": False}),
        "texts": texts,
        "diffs": diffs,
    }

    out = args.out or os.path.join(d, "dashboard.html")
    payload = json.dumps(data, ensure_ascii=False).replace("</script>", "<\\/script>")
    doc = (TEMPLATE
           .replace("__TITLE__", html.escape(data["name"]))
           .replace("__DATA__", payload))
    with open(out, "w", encoding=ENC) as fh:
        fh.write(doc)
    print("wrote %s (%.1f KB)" % (out, len(doc) / 1024.0))


if __name__ == "__main__":
    main()
