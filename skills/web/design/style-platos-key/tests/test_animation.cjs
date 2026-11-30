const {test} = require('node:test');
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const {join} = require('node:path');
const vm = require('node:vm');
const file = join(__dirname, '../assets/example.html');
function harness(reduced=false){
 const html=readFileSync(file,'utf8'); const script=html.match(/<script[^>]*>([\s\S]*?)<\/script>/)?.[1]; assert.ok(script,'inline animation script');
 class E {constructor(){this.attrs={};this.listeners={};this.hidden=false;this.textContent='';this.dataset={};} addEventListener(t,f){this.listeners[t]=f} click(){this.listeners.click?.()} setAttribute(k,v){this.attrs[k]=String(v)} getAttribute(k){return this.attrs[k]}}
 const buttons=[0,1,2].map(i=>{let e=new E();e.dataset.step=String(i);return e}); const figure=new E();figure.dataset={};const controls=new E();const play=new E();const status=new E();let callback=null;
 const doc={querySelector:s=>({'[data-animation]':figure,'[data-animation-controls]':controls,'[data-play]':play,'[data-animation-status]':status}[s]),querySelectorAll:s=>s==='[data-step]'?buttons:[]};
 const win={matchMedia:()=>({matches:reduced,addEventListener(){}}),setInterval:f=>(callback=f,1),clearInterval:()=>{callback=null}};
 vm.runInNewContext(script,{document:doc,window:win}); return {html,buttons,figure,controls,play,status,tick:()=>callback?.(),isPlaying:()=>!!callback};
}
test('stages synchronize scene, selected control, and explanation',()=>{const h=harness();assert.equal(h.figure.dataset.stage,'0'); h.buttons[1].click(); assert.equal(h.figure.dataset.stage,'1');assert.equal(h.buttons[1].getAttribute('aria-pressed'),'true');assert.match(h.status.textContent,/map/i);h.buttons[2].click();assert.equal(h.figure.dataset.stage,'2');assert.match(h.status.textContent,/deliver/i)});
test('play, pause and stage selection control one timeline',()=>{const h=harness();assert.equal(h.isPlaying(),false);h.play.click();assert.equal(h.isPlaying(),true);h.tick();assert.equal(h.figure.dataset.stage,'1');h.play.click();assert.equal(h.isPlaying(),false);h.play.click();h.buttons[2].click();assert.equal(h.isPlaying(),false);assert.equal(h.figure.dataset.stage,'2')});
test('reduced motion stays static while controls remain usable',()=>{const h=harness(true);h.play.click();assert.equal(h.isPlaying(),false);h.buttons[2].click();assert.equal(h.figure.dataset.stage,'2')});
test('figure includes responsive SVG, offline fallback, and motion preferences',()=>{const h=harness();assert.match(h.html,/<svg[\s\S]*?viewBox=/);assert.match(h.html,/<noscript>/);assert.match(h.html,/prefers-reduced-motion/);assert.doesNotMatch(h.html,/<script\s+src=/)});
