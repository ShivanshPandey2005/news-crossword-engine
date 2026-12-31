"""Turn the final puzzle files into one playable page: python make_page.py -> outputs/play.html"""
import json
from pathlib import Path

PAGE = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>News crosswords</title><style>
:root{--ink:#1d2430;--bg:#f6f4ee;--card:#fff;--line:#cfcabd;--hit:#ffe9a8;--word:#fff6da;--ok:#1c7a4d;--bad:#b3372b}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.45 Georgia,serif}
main{max-width:980px;margin:auto;padding:24px 16px}h1{margin:0 0 4px;font-size:28px}button{font:inherit;padding:7px 12px;border:1px solid var(--ink);background:var(--card);color:var(--ink);border-radius:6px;cursor:pointer}
button[aria-pressed=true]{background:var(--ink);color:#fff}.bar{display:flex;gap:8px;flex-wrap:wrap;margin:14px 0}
.play{display:flex;gap:28px;flex-wrap:wrap}#grid{display:grid;grid-template-columns:repeat(9,minmax(0,1fr));width:min(100%,414px);align-self:flex-start;gap:2px}
.c{position:relative;aspect-ratio:1}.c input{width:100%;height:100%;border:1px solid var(--ink);background:var(--card);text-align:center;font:600 20px Georgia,serif;text-transform:uppercase;padding:0;border-radius:0;color:var(--ink)}
.c span{position:absolute;left:3px;top:1px;font-size:10px;pointer-events:none}.w input{background:var(--word)}.c input:focus{background:var(--hit);outline:2px solid var(--ink)}
.ok input{color:var(--ok)}.bad input{color:var(--bad)}.clues{flex:1;min-width:270px}h2{font-size:17px;margin:0 0 6px}ol{list-style:none;margin:0 0 16px;padding:0}
li{padding:5px 6px;cursor:pointer;border-radius:4px}li.on{background:var(--hit)}li b{display:inline-block;min-width:28px}small a{color:inherit}#msg{min-height:24px}</style></head><body><main>
<h1>News crosswords</h1><div>Every clue comes from that day's news.</div><div class="bar" id="tabs"></div><div class="play"><div id="grid"></div><div class="clues" id="clues"></div></div>
<div class="bar"><button id="check">Check</button><button id="reveal">Reveal and show sources</button><button id="clear">Clear</button></div><div id="msg" role="status"></div></main><script>
const P=__DATA__;let p,cur,cells;const $=i=>document.getElementById(i);
const pos=w=>[...w.answer].map((_,i)=>(w.row-1+(w.direction=='down'?i:0))*9+w.col-1+(w.direction=='across'?i:0));
function pick(w,f){cur=w;for(const k in cells)cells[k].d.classList.remove('w');pos(w).forEach(k=>cells[k].d.classList.add('w'));document.querySelectorAll('li').forEach(l=>l.classList.toggle('on',l.dataset.id==w.id));if(f)(pos(w).map(k=>cells[k].i).find(i=>!i.value)||cells[pos(w)[0]].i).focus()}
function step(k,d){const q=pos(cur),n=q[q.indexOf(k)+d];if(n!=null)cells[n].i.focus()}
function load(n){p=P[n];cells={};$('msg').textContent='';[...$('tabs').children].forEach((b,i)=>b.setAttribute('aria-pressed',i==n));$('grid').innerHTML='';
p.grid.join('').split('').forEach((ch,k)=>{const d=document.createElement('div');d.className='c';if(ch!='#'){const i=document.createElement('input');i.autocomplete='off';i.setAttribute('aria-label',`Row ${1+(k/9|0)}, column ${k%9+1}`);
const at=p.words.filter(w=>pos(w).includes(k)),s=p.words.find(w=>pos(w)[0]==k);if(s){const t=document.createElement('span');t.textContent=parseInt(s.id);d.append(t)}
i.onfocus=()=>{if(!at.includes(cur))pick(at[0]);i.select()};i.onclick=()=>{if(at.length>1&&d.dataset.f){pick(at.find(w=>w!=cur))}d.dataset.f=1};i.onblur=()=>delete d.dataset.f;
i.oninput=e=>{i.value=(e.data||i.value).replace(/[^a-z]/gi,'').slice(-1).toUpperCase();d.classList.remove('ok','bad');if(i.value)step(k,1)};i.onkeydown=e=>{if(e.key=='Backspace'&&!i.value){step(k,-1);e.preventDefault()}};d.append(i);cells[k]={d,i,ch}}$('grid').append(d)});clues();pick(p.words[0])}
function clues(src){$('clues').innerHTML='';for(const dir of['across','down']){const h=document.createElement('h2');h.textContent=dir[0].toUpperCase()+dir.slice(1);const o=document.createElement('ol');
p.words.filter(w=>w.direction==dir).forEach(w=>{const l=document.createElement('li');l.dataset.id=w.id;const b=document.createElement('b');b.textContent=parseInt(w.id);l.append(b,`${w.clue} (${w.answer.length})`);
if(src){const s=document.createElement('small'),a=document.createElement('a');a.href=w.source.url;a.textContent=w.source.title;s.append(document.createElement('br'),a);l.append(s)}l.onclick=()=>pick(w,1);o.append(l)});$('clues').append(h,o)}}
P.forEach((q,n)=>{const b=document.createElement('button');b.textContent=q.news_date;b.onclick=()=>load(n);$('tabs').append(b)});
$('check').onclick=()=>{let r=0;for(const k in cells){const c=cells[k];c.d.classList.remove('ok','bad');if(c.i.value)c.d.classList.add(c.i.value==c.ch?'ok':'bad')}p.words.forEach(w=>r+=pos(w).every(k=>cells[k].i.value==cells[k].ch));$('msg').textContent=`${r} of 8 words solved.`+(r==8?' Well done!':'')};
$('reveal').onclick=()=>{for(const k in cells)cells[k].i.value=cells[k].ch;clues(1);$('msg').textContent='In our run: '+p.plays.map(x=>`${x.persona.replaceAll('_',' ')} solved ${x.words_solved}`).join(', ')+'.'};$('clear').onclick=()=>load(P.indexOf(p));load(0);
</script></body></html>"""

if __name__ == "__main__":
    if not Path("outputs/final-3.json").exists():
        raise SystemExit("no final puzzles yet: run `python run.py final` first")
    data = [json.loads(Path(f"outputs/final-{n}.json").read_text()) for n in (1, 2, 3)]
    Path("outputs/play.html").write_text(PAGE.replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")), encoding="utf-8")
    print("wrote outputs/play.html")
