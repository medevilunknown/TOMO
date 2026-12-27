<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><link rel=icon href="data:image/jpeg;base64,AVATAR_DATA"><title>Tomo • Explorer</title>
<style>
*{box-sizing:border-box}body{margin:auto;max-width:1120px;padding:clamp(14px,4vw,46px);background:#fff5e3;color:#211920;font:16px/1.55 system-ui}
img{display:block;width:100%;border:2px solid;border-radius:5px}
header,nav{display:flex;gap:10px;justify-content:space-between;flex-wrap:wrap}header,small{font:bold 12px monospace;letter-spacing:.09em;text-transform:uppercase}header{margin:15px 0}
h1,h2{font-family:Georgia,serif;line-height:1.05;letter-spacing:-.035em}h1{font-size:clamp(34px,5vw,60px);margin:26px 0 12px}h2{font-size:28px;margin:14px 0}
nav{border-top:2px solid;padding-top:20px}button,select,input{background:#fffdf6;border:1.5px solid #211920;border-radius:5px;font:inherit;color:inherit;padding:11px;min-width:0;max-width:100%}input{flex:1 1 235px}button{background:#ffc074;cursor:pointer;font-weight:700;box-shadow:2px 2px #211920}#h{background:#dcd5e9}button:hover{background:#f3ac9f}
label{display:block;margin:18px 0;font-weight:600}label input{display:block;width:100%;margin-top:5px;font-weight:400}
main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(305px,100%),1fr));gap:18px;align-items:start}
article{border-top:3px solid;padding:18px 6px;overflow-wrap:anywhere}small{background:#f3ac9f;padding:4px 7px}article:nth-child(3n+2) small{background:#dcd5e9}article:nth-child(3n) small{background:#ffc074}
a,summary{color:#76352b;font-weight:700;cursor:pointer}pre{white-space:pre-wrap;font:inherit;background:#fffdf6;border-left:3px solid;padding:14px}*:focus-visible{outline:3px solid #603ea1;outline-offset:3px}
button svg{vertical-align:middle;width:20px;height:20px}</style>
<img src="data:image/jpeg;base64,COVER_DATA" alt="Tomo. A tiger riding a woolly mammoth at sunset.">
<header>Community field guide <span>Offline edition / 01</span></header>
<h1>What are you trying to make?</h1>
<p>59 recipes · 6 AI setups · 8 harnesses &nbsp; / &nbsp; Keyword search, offline snapshot</p>
<nav><input id=q aria-label=Search placeholder="Try feet sliding, legacy code, hf datasets…"><select id=n aria-label=Niche><option value="">All niches</option></select><button id=setups>SETUPS_ICON AI setups</button><button id=h>HARNESS_ICON Harnesses</button></nav>
<label>Your brief <input id=b placeholder="Optional — fill every prompt with your own task"></label>
<p id=count aria-live=polite></p><main id=results></main>
<script>
const rows=ROWS, plays=PLAYS, $=id=>document.getElementById(id), q=$('q'),n=$('n'),b=$('b'),h=$('h'),out=$('results')
for(let x of [...new Set(rows.map(r=>r.niche))].sort())n.add(new Option(x,x))
function el(parent,t,s){let e=document.createElement(t);e.textContent=s;parent.append(e);return e}
function tokens(s){return new Set(s.toLowerCase().match(/\w+/g)||[])}
function render(){
out.replaceChildren()
let keys=[...tokens(q.value)].filter(k=>!'a an for the how my to it is and i this with'.split(' ').includes(k))
function score(r){return ['term','aliases','niche','meaning'].reduce((v,k,i)=>v+[5,4,3,1][i]*keys.filter(w=>tokens(r[k]).has(w)).length,0)}
let matches=rows.filter(r=>(!n.value||n.value==r.niche)&&(!keys.length||score(r))).sort((a,b)=>score(b)-score(a))
$('count').textContent=matches.length?matches.length+' recipes · External references are unreviewed leads.':'No match. Try another term or clear the niche.'
for(let r of matches){let a=el(out,'article','');el(a,'small',r.niche.toUpperCase());el(a,'h2',r.term);el(a,'p',r.meaning);let d=el(a,'details','');el(d,'summary','Prompt & quality check');let p=el(d,'pre',r.prompt.replace('[brief]',()=>b.value||'[brief]'));let c=el(d,'button','Copy prompt');c.onclick=async()=>{try{await navigator.clipboard.writeText(p.textContent);c.textContent='Copied'}catch{window.getSelection().selectAllChildren(p);c.textContent='Text selected — copy manually'}};el(d,'p','Check · '+r.check);let link=el(d,'a',new URL(r.reference).hostname+' ↗');link.href=r.reference;link.target='_blank';link.rel='noopener noreferrer'}
}
document.getElementById('setups').onclick=()=>{q.value='';n.value='AI Setups';render()};q.oninput=n.onchange=b.oninput=render
h.onclick=()=>{if($('count').textContent.startsWith('8 playbooks'))return render();out.replaceChildren();$('count').textContent='8 playbooks · Select Harnesses again to return to recipes.';for(let [k,r] of Object.entries(plays)){let a=el(out,'article','');el(a,'small',k.toUpperCase());el(a,'h2',r.use);let ol=el(a,'ol','');for(let s of r.steps)el(ol,'li',s);el(a,'p',r.stop)}}
render()
</script></html>
