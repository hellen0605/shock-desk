/* Interactive map. Data: map.json (made daily by map_data.py) and the shocks in data.json. Original code; draws with d3. */
(async()=>{
const $=i=>document.getElementById(i),E=x=>String(x??'').replace(/[&<>"']/g,c=>'&#'+c.charCodeAt()+';');
const get=f=>fetch(f,{cache:f.endsWith('map.json')?'no-store':'default'}).then(r=>{if(!r.ok)throw Error(f);return r.json()});
let M,S,land;try{[M,S,land]=await Promise.all([get('map.json'),window.SHOCK,get('lib/land-110m.json')])}catch(e){$('info').innerHTML='<p>The map data did not load. The rest of the page still works.</p>';return}
const calm=matchMedia('(prefers-reduced-motion:reduce)').matches,N=M.months.length,S0=M.months.indexOf(M.ships_from);
const lo=topojson.feature(land,land.objects.land);let hi=null;get('lib/land-50m.json').then(t=>{hi=topojson.feature(t,t.objects.land);paint()}).catch(()=>{});
const cv=$('cv'),cx=cv.getContext('2d'),mn=(m,l)=>new Date(m+'-15').toLocaleDateString('en-GB',{month:l||'long',year:'numeric'});
const col=d3.scaleLinear([0,.5,.9,1.1,1.6],['#ff6547','#ff9a7a','#b9b2a8','#b9b2a8','#5fb0f0']).clamp(true);
let W=1,H=1,t=N-1,globe=true,on={s:true,c:false,n:true},chain=null,news=[],k=1,c=[58,20],sel=null,hov=null,moving=false,P,hits=[],awake=false;
const shocks=S.shocks.map(x=>({...x,id:'shock-'+x.date,i:M.months.indexOf(x.date.slice(0,7))})).filter(x=>x.i>=0);
const ships=(s,i)=>i===N-1&&s.recent!=null?s.recent:i<S0?null:s.ships[i-S0],ratio=(s,i)=>{const v=ships(s,i);return v==null||!s.normal?null:v/s.normal};
const risk=(q,i)=>{for(let j=i;j>=Math.max(0,i-2);j--)if(q.risk[j]!=null)return{v:q.risk[j],m:M.months[j]};return null};
const all=[...M.straits.map(s=>(s.k='s',s)),...M.countries.map(s=>(s.k='c',s))],pct=x=>x<.1?(100*x).toFixed(x?1:0)+'%':Math.round(100*x)+'%';

function proj(){const base=globe?Math.min(W,H)/2.12:Math.max(W/5.47,H/2.75);
 P=globe?d3.geoOrthographic().rotate([-c[0],-c[1]]).clipAngle(90):d3.geoNaturalEarth1().rotate([-c[0],0]).center([0,c[1]]);P.scale(base*k).translate([W/2,H/2]).precision(.4)}
const seen=q=>!globe||d3.geoDistance([q.lon,q.lat],c)<1.5;
let raf=0;const paint=()=>{if(!raf)raf=requestAnimationFrame(()=>{raf=0;draw()})};
function draw(){proj();const d=devicePixelRatio||1,path=d3.geoPath(P,cx);cx.setTransform(d,0,0,d,0,0);cx.clearRect(0,0,W,H);
 cx.beginPath();path({type:'Sphere'});cx.fillStyle='#12303d';cx.fill();
 cx.beginPath();path(d3.geoGraticule10());cx.strokeStyle='#1d404f';cx.lineWidth=1;cx.stroke();
 cx.beginPath();path((k>1.8&&!moving&&hi)||lo);cx.fillStyle='#35484a';cx.fill();cx.strokeStyle='#56706f';cx.lineWidth=.7;cx.stroke();
 hits=[];const lab=[];
 if(on.c)for(const q of M.countries){const v=risk(q,t);if(!v||!seen(q))continue;const[x,y]=P([q.lon,q.lat]),r=Math.max(1.5,Math.sqrt(v.v)*9*Math.min(1.7,Math.sqrt(k)));
  cx.beginPath();cx.arc(x,y,r,0,7);cx.fillStyle='#f0b94d22';cx.fill();cx.strokeStyle='#f0b94d';cx.lineWidth=1.6;cx.stroke();hits.push({q,x,y,r});if(q===sel||q===hov||(k>2.6&&r>9))lab.push({q,x,y,r,p:q===sel?0:3})}
 if(on.s)for(const q of M.straits){if(!seen(q))continue;const a=ratio(q,t),[x,y]=P([q.lon,q.lat]),r=(chain?.62:1)*(4+Math.sqrt(q.normal||1)*.62)*Math.min(1.6,Math.sqrt(k));
  cx.beginPath();cx.arc(x,y,r,0,7);if(a==null){cx.strokeStyle='#8b8f8d';cx.lineWidth=1.4;cx.stroke()}else{cx.fillStyle=col(a);cx.fill();cx.strokeStyle='#0e2029';cx.lineWidth=1.5;cx.stroke()}
  hits.push({q,x,y,r});if(q===sel||q===hov||(!chain&&((a!=null&&a<.6&&q.normal>10)||k>2.2)))lab.push({q,x,y,r,p:q===sel?0:a!=null&&a<.6?1:2,a})}
 if(sel&&sel.k==='x'&&sel.lib&&sel.lib.loc){const l=sel.lib.loc,z={lon:l[0],lat:l[1]};if(seen(z)){const[x,y]=P(l);cx.beginPath();cx.moveTo(x,y-13);cx.lineTo(x+13,y);cx.lineTo(x,y+13);cx.lineTo(x-13,y);cx.closePath();cx.strokeStyle='#fff';cx.lineWidth=3;cx.stroke();cx.fillStyle='#ff7a5c55';cx.fill()}}
 if(on.n&&!chain)for(const q of news){if(!seen(q))continue;const[x,y]=P([q.lon,q.lat]),r=4+Math.min(4,q.n);cx.beginPath();cx.moveTo(x,y-r);cx.lineTo(x+r,y);cx.lineTo(x,y+r);cx.lineTo(x-r,y);cx.closePath();cx.fillStyle='#86c5ea';cx.fill();cx.strokeStyle='#0e2029';cx.lineWidth=1.5;cx.stroke();hits.push({q,x,y,r:r+2})}
 if(chain){const L=chain.pts;cx.lineCap='round';for(let i=1;i<=chain.at;i++){const f=d3.geoInterpolate(L[i].loc,L[i-1].loc),far=d3.geoDistance(L[i].loc,L[i-1].loc),cur=i===chain.at,u=cur?chain.u:1;const pts=d3.range(0,1.001,.02).map(v=>f(1-v)).filter((_,j)=>j/50<=u);
   if(far>.01){cx.beginPath();path({type:'LineString',coordinates:pts});cx.strokeStyle='#0e2029';cx.lineWidth=6;cx.stroke();cx.beginPath();path({type:'LineString',coordinates:pts});cx.strokeStyle=cur?'#ff7a5c':'#e9e4d4';cx.lineWidth=2.5;cx.stroke()}}
  for(let i=0;i<=chain.at;i++){const z={lon:L[i].loc[0],lat:L[i].loc[1],name:L[i].place};if(!seen(z))continue;const[x,y]=P(L[i].loc),cur=i===chain.at,r=cur?14:11;cx.beginPath();cx.arc(x,y,r,0,7);cx.fillStyle=cur?'#ff7a5c':'#e9e4d4';cx.fill();cx.strokeStyle='#0e2029';cx.lineWidth=2;cx.stroke();cx.fillStyle='#0e2029';cx.font='700 14px Archivo,system-ui,sans-serif';cx.textAlign='center';cx.textBaseline='middle';cx.fillText(i+1,x,y+.5);cx.textAlign='start';if(cur)lab.push({q:z,x,y,r,p:-1})}}
 if(sel&&sel.k!=='x'&&!chain){const h=hits.find(h=>h.q===sel);if(h){cx.beginPath();cx.arc(h.x,h.y,h.r+5,0,7);cx.strokeStyle='#fff';cx.lineWidth=2;cx.stroke()}}
 cx.font='600 14px Archivo,system-ui,sans-serif';cx.textBaseline='middle';const box=[[0,0,W-60,W<520?100:56],...(W<760?[]:[[0,H-80,W,H]])];
 for(const l of lab.sort((a,b)=>a.p-b.p)){const s=l.q.name+(l.a!=null&&l.p<2?' '+pct(l.a):''),w=cx.measureText(s).width;let bx=l.x+l.r+6;if(bx+w>W-6)bx=l.x-l.r-6-w;const b=[bx-3,l.y-10,bx+w+3,l.y+10];
  if(bx<2||l.y<8||l.y>H-8||(l.p&&box.some(o=>b[0]<o[2]&&b[2]>o[0]&&b[1]<o[3]&&b[3]>o[1])))continue;box.push(b);cx.lineWidth=4;cx.strokeStyle='#0e2029';cx.lineJoin='round';cx.strokeText(s,bx,l.y);cx.fillStyle='#fff';cx.fillText(s,bx,l.y)}}

function spark(vals,from,norm,colour){const w=300,h=110,mx=d3.max(vals,v=>v||0)||1,m=Math.max(mx,norm||0),bw=w/vals.length,cur=t-from;
 return `<svg id="spk" data-from="${from}" data-n="${vals.length}" viewBox="0 0 ${w} ${h}" preserveAspectRatio="none" role="img" aria-label="Monthly history. Click to move the map to a month">${vals.length>150?`<path d="M0 ${h}${vals.map((v,i)=>`L${(i*bw).toFixed(1)} ${(h-(v||0)/m*(h-6)).toFixed(1)}`).join('')}L${w} ${h}Z" fill="${colour}"/>`:vals.map((v,i)=>v==null?'':`<rect x="${(i*bw).toFixed(2)}" y="${(h-v/m*(h-6)).toFixed(1)}" width="${(bw*.82).toFixed(2)}" height="${Math.max(1,v/m*(h-6)).toFixed(1)}" fill="${i===cur?'#fff':colour(v)}"/>`).join('')}${norm?`<line x1="0" x2="${w}" y1="${h-norm/m*(h-6)}" y2="${h-norm/m*(h-6)}" stroke="#fff" stroke-dasharray="4 4" vector-effect="non-scaling-stroke"/>`:''}${cur>=0&&vals.length>150?`<line x1="${cur*bw}" x2="${cur*bw}" y1="0" y2="${h}" stroke="#fff" stroke-width="2" vector-effect="non-scaling-stroke"/>`:''}</svg>`}
const yr=(a,b)=>`<div class="dim" style="display:flex;justify-content:space-between;font-size:13px;margin-bottom:12px"><span>${a}</span><span>Tap a month to go there</span><span>${b}</span></div>`;
function info(){const q=sel;if(!q){$('info').innerHTML='<h2>Tap anything on the map</h2><p class="dim">Filled dots are straits, coloured by ship traffic. Yellow rings are countries, sized by how often the news links them to conflict.</p>';return}
 let h='';if(q.k==='s'){const v=ships(q,t),a=ratio(q,t),last=t===N-1&&q.recent!=null;
  h=`<h2>${E(q.name)}</h2>`+(v==null?`<p>No ship data before ${mn(M.ships_from)}. Move the slider right.</p>`:`<b class="n">${pct(a)} of normal</b><p>${v.toFixed(v<10?1:0)} ships a day ${last?'in the week to '+new Date(q.through+'T12:00').toLocaleDateString('en-GB',{day:'numeric',month:'long',year:'numeric'}):'in '+mn(M.months[t])}. Normal is ${Math.round(q.normal)}, the average for 2022 and 2023.</p>${(last?q.recent_tankers:q.tankers[t-S0])!=null?`<p>Tankers: ${(last?q.recent_tankers:q.tankers[t-S0]).toFixed(1)} a day.</p>`:''}`)
  +spark(q.ships,S0,q.normal,v=>col(v/q.normal))+yr(M.ships_from.slice(0,4),M.months[N-1].slice(0,4))+'<p class="dim">Counted from ship radio signals. Ships that switch theirs off are missed, so a crisis can look emptier than it is.</p>'}
 else if(q.k==='c'){const v=risk(q,t);h=`<h2>${E(q.name)}</h2>`+(v?`<b class="n">${(v.v/q.usual).toFixed(1)}× its usual</b><p>${v.v.toFixed(2)}% of newspaper articles linked it to geopolitical risk in ${mn(v.m)}. Its 1985 to 2019 average was ${q.usual.toFixed(2)}%.</p>`:'<p>No reading for this month.</p>')+spark(q.risk,0,null,'#f0b94d')+yr(M.months[0].slice(0,4),M.months[N-1].slice(0,4))+'<p class="dim">Context only. In our test, risk in single countries did not improve the oil forecast. It reflects mostly United States newspapers.</p>'}
 else{const m=q.move_5d_pct,f=q.kept_after_120d,low=M.straits.map(s=>[s,ratio(s,q.i)]).filter(z=>z[1]!=null&&z[0].normal>10).sort((a,b)=>a[1]-b[1])[0],top=M.countries.map(s=>[s,risk(s,q.i)]).filter(z=>z[1]&&z[0].id!=='united-states').sort((a,b)=>b[1].v-a[1].v).slice(0,3);
  const near=S.shocks.filter(o=>o!==q&&o.date!==q.date&&o.lib&&q.lib&&o.path!=='open'&&!o.lib.overtaken&&(o.move_5d_pct>0)===(m>0)).map(o=>[o,(o.lib.supply===q.lib.supply?3:0)+(o.lib.type===q.lib.type?2:0)+(Math.abs(o.level-q.level)<.15?1:0)]).filter(z=>z[1]>1).sort((a,b)=>b[1]-a[1]||(b[0].date>a[0].date?1:-1)).slice(0,4);
  h=(q.lib?`<p class="dim" style="margin:0">Oil shock</p><h2>${E(q.lib.title)}</h2><p>${E(q.lib.what)}${q.lib.then?' '+E(q.lib.then):''}</p><p class="dim">Source: ${q.lib.src.map(x=>`<a href="${E(x[1])}" style="color:inherit">${E(x[0])}</a>`).join(', ')}</p>`:'')+`<h2 style="${q.lib?'font-size:17px':''}">${q.lib?'':'Oil shock, '}${new Date(q.date+'T12:00').toLocaleDateString('en-GB',{day:'numeric',month:'long',year:'numeric'})}</h2><b class="n">${m>0?'+':'−'}${Math.abs(m).toFixed(0)}% in 5 days</b><p>${q.path==='open'?'Too early to say whether it lasts.':q.path==='lasted'?`It lasted: ${f>1?'the move had grown':Math.round(f*100)+'% of the move was left'} after 120 trading days.`:`It faded: ${f<=0?'the move had fully reversed':Math.round(f*100)+'% of the move was left'} after 120 trading days.`}</p><p>Most in the risk news that month, outside the United States: ${top.map(z=>E(z[0].name)).join(', ')}.</p>${low?`<p>Emptiest strait: ${E(low[0].name)}, at ${pct(low[1])} of normal.</p>`:''}`+(near.length?`<h2 style="font-size:17px;margin-top:14px">Most like it</h2>${near.map(([o])=>`<p style="margin:0 0 6px"><a href="#" data-s="${o.date}" style="color:inherit">${E(o.lib.title)}, ${o.date.slice(0,4)}</a>: ${o.path}</p>`).join('')}<p class="dim" style="margin-top:8px">Matched on direction, supply, cause and price level. Past cases, not a forecast.</p>`:q.lib?'':'<p class="dim">No source for the cause yet. Things in the same month did not necessarily cause it.</p>')}
 $('info').innerHTML=h;$('info').scrollTop=0;const sp=$('spk');if(sp)sp.onclick=e=>{const b=sp.getBoundingClientRect();setT(+sp.dataset.from+Math.floor((e.clientX-b.left)/b.width*sp.dataset.n))}}

function line(){const s=$('tl'),w=s.clientWidth,h=s.clientHeight,p=8,X=i=>p+i/(N-1)*(w-2*p),mx=d3.max(M.brent),Y=v=>h-20-v/mx*(h-34);
 s.innerHTML=`<path d="M${X(0)} ${h-20}${M.brent.map((v,i)=>`L${X(i).toFixed(1)} ${Y(v).toFixed(1)}`).join('')}L${X(N-1)} ${h-20}Z" fill="#1f3b48"/><path d="M${M.brent.map((v,i)=>`${X(i).toFixed(1)} ${Y(v).toFixed(1)}`).join('L')}" fill="none" stroke="#b9b2a8" stroke-width="1.5"/><text x="${p}" y="12" font-size="13" fill="#9db2b5">Oil price, with shocks in red. Tap one.</text>`
 +M.months.map((m,i)=>m.endsWith('-01')&&+m.slice(0,4)%(w<560?10:5)===0?`<text x="${X(i)}" y="${h-4}" font-size="13" fill="#9db2b5" text-anchor="middle">${m.slice(0,4)}</text>`:'').join('')
 +`<line x1="${X(t)}" x2="${X(t)}" y1="16" y2="${h-20}" stroke="#fff" stroke-width="2"/>`+shocks.map((q,j)=>`<g data-j="${j}" style="cursor:pointer"><circle cx="${X(q.i)}" cy="${Y(M.brent[q.i])}" r="12" fill="transparent"/><circle cx="${X(q.i)}" cy="${Y(M.brent[q.i])}" r="${q===sel?7:5}" fill="#ff7a5c" stroke="${q===sel?'#fff':'#0e2029'}" stroke-width="2"/></g>`).join('')}
const openShock=d=>{const q=shocks.find(q=>q.date===d);if(!q)return;chain=null;window.onPlace&&onPlace();q.k='x';stop();t=q.i;sel=q;sync();if(q.lib&&q.lib.loc)fly(q.lib.loc,Math.max(k,globe?1.4:2))};
$('info').addEventListener('click',e=>{const a=e.target.closest('a[data-s]');if(a){e.preventDefault();openShock(a.dataset.s)}});
$('tl').addEventListener('click',e=>{const g=e.target.closest('g[data-j]');if(g)return openShock(shocks[+g.dataset.j].date);const b=$('tl').getBoundingClientRect();setT(Math.round((e.clientX-b.left-8)/(b.width-16)*(N-1)))});

let full=false;function list(){const v=M.straits.map(s=>[s,ratio(s,t)]).filter(z=>z[1]!=null&&(full||z[0].normal>10)).sort((a,b)=>a[1]-b[1]);
 $('lsay').textContent=v.length?(t===N-1?'Latest week':mn(M.months[t]))+', as a share of the 2022 to 2023 average. Tap one to see it on the map.':'No ship data for '+mn(M.months[t])+'. It starts in 2019.';
 $('list').innerHTML=(full?v:v.slice(0,6)).map(([s,a])=>`<button data-id="${E(s.id)}"><span>${E(s.name)}</span><i class="${a<.6?'lo':''}" style="width:${Math.min(100,a/1.6*100)}%"></i><span>${pct(a)}</span></button>`).join('');$('lall').textContent=full?'Show fewer':'Show all straits';$('lall').hidden=!v.length}
$('lall').onclick=()=>{full=!full;list()};$('list').onclick=e=>{const b=e.target.closest('button');if(b){pick(all.find(q=>q.id===b.dataset.id),true);$('deck').scrollIntoView({behavior:calm?'auto':'smooth'})}};

function sync(){t=Math.max(0,Math.min(N-1,t));$('sl').value=t;$('sl').setAttribute('aria-valuetext',mn(M.months[t]));$('mon').textContent=mn(M.months[t],'short');$('now').disabled=t===N-1;
 const x=shocks.find(q=>q.i===t);$('tsay').textContent=`Oil averaged $${M.brent[t].toFixed(0)}.`+(x?` Shock this month: ${x.move_5d_pct>0?'+':'−'}${Math.abs(x.move_5d_pct).toFixed(0)}% in 5 days.`:t<S0?' Ship data starts in 2019.':'');paint();line();info();list();
 try{history.replaceState(null,'','#'+(sel?sel.id:'map')+(t===N-1?'':'_'+M.months[t]))}catch(e){}}
function setT(i,keep){if(!keep)stop();t=i;if(sel&&sel.k==='x'&&sel.i!==t)sel=null;sync()}
let tm=0;const stop=()=>{clearInterval(tm);tm=0;$('play').textContent='Play'};
$('play').onclick=()=>{if(tm)return stop();if(t>=N-1)t=S0;$('play').textContent='Pause';tm=setInterval(()=>{if(t>=N-1)return stop();setT(t+1,true)},260)};
$('now').onclick=()=>setT(N-1);$('sl').max=N-1;$('sl').oninput=e=>setT(+e.target.value);

let an=0;function fly(to,z){cancelAnimationFrame(an);const a=c.slice(),k0=k,d=((to[0]-a[0]+540)%360)-180;if(calm){c=to.slice();k=z;return paint()}const s=performance.now();moving=true;
 (function f(n){const u=Math.min(1,(n-s)/650),e=d3.easeCubicInOut(u);c=[a[0]+d*e,a[1]+(to[1]-a[1])*e];k=k0*Math.pow(z/k0,e);if(u<1)an=requestAnimationFrame(f);else moving=false;draw()})(s)}
function pick(q,go){if(q&&q.k==='n'){window.onNews&&onNews(q);return}chain=null;sel=q;if(q)window.onPlace&&onPlace();if(q&&q.k==='s'&&!on.s)tog('s','l1');if(q&&q.k==='c'&&!on.c)tog('c','l2');if(q&&go)fly([q.lon,q.lat],Math.max(k,globe?2:3));sync()}
const tog=(l,b)=>{on[l]=!on[l];$(b).setAttribute('aria-pressed',on[l]);paint()};$('l1').onclick=()=>tog('s','l1');$('l2').onclick=()=>tog('c','l2');$('l3').onclick=()=>tog('n','l3');
const pj=()=>$('pj').textContent=globe?'Flat map':'Globe';$('pj').onclick=()=>{globe=!globe;k=1;pj();paint()};pj();
const V=[[[58,20],1],[[53,26],5],[[40,20],4],[[122,20],2.6]];$('go').onclick=e=>{const b=e.target.closest('button');if(b){const v=V[+b.dataset.v];fly(v[0],v[1])}};
const zoom=f=>{k=Math.max(.8,Math.min(24,k*f));paint()};$('zi').onclick=()=>fly(c,Math.min(24,k*1.7));$('zo').onclick=()=>fly(c,Math.max(.8,k/1.7));
const pan=(dx,dy)=>{const g=57.3/P.scale();c=[((c[0]-dx*g*(globe?1:1.15)+540)%360)-180,Math.max(-75,Math.min(75,c[1]+dy*g))];paint()};
const hit=(x,y,m)=>{let b=null,bd=1e9;for(const h of hits){const d=Math.hypot(h.x-x,h.y-y),q=d-h.r;if(q<m&&d-(h.q.k==='s'?12:0)<bd){bd=d-(h.q.k==='s'?12:0);b=h}}return b};
const at=e=>{const b=cv.getBoundingClientRect();return[e.clientX-b.left,e.clientY-b.top]},pts=new Map;let trav=0,pin=0;
const tip=h=>{const m=$('mt');m.hidden=!h;if(!h)return;const q=h.q,a=q.k==='n'?1:q.k==='s'?ratio(q,t):risk(q,t);m.textContent=q.name+': '+(q.k==='n'?q.n+(q.n===1?' headline':' headlines'):a==null?'no data':q.k==='s'?pct(a)+' of normal traffic':(a.v/q.usual).toFixed(1)+'× its usual news risk');m.style.left=Math.max(4,Math.min(W-m.offsetWidth-4,h.x-m.offsetWidth/2))+'px';m.style.top=Math.max(4,h.y-h.r-42)+'px'};
cv.onpointerdown=e=>{pts.set(e.pointerId,at(e));trav=0;pin=0;awake=true;try{cv.setPointerCapture(e.pointerId)}catch(_){}};
cv.onpointermove=e=>{const p=at(e),o=pts.get(e.pointerId);if(!o){const h=hit(...p,6);if((h&&h.q)!==hov){hov=h?h.q:null;cv.style.cursor=h?'pointer':'';paint()}tip(h);return}
 trav+=Math.hypot(p[0]-o[0],p[1]-o[1]);if(trav>5){tip(null);cv.classList.add('drag');moving=true;const n=pts.size;pan((p[0]-o[0])/n,(e.pointerType==='touch'&&n<2?0:p[1]-o[1])/n)}pts.set(e.pointerId,p);
 if(pts.size===2){const[a,b]=[...pts.values()],d=Math.hypot(a[0]-b[0],a[1]-b[1]);if(pin)zoom(d/pin);pin=d}};
const up=e=>{const p=pts.get(e.pointerId);pts.delete(e.pointerId);pin=0;cv.classList.remove('drag');moving=false;if(p&&e.type==='pointerup'&&trav<=5&&!pts.size){const h=hit(...p,e.pointerType==='touch'?16:6);tip(null);if(h)pick(h.q);else if(sel){sel=null;sync()}}paint()};
cv.onpointerup=cv.onpointercancel=up;cv.onpointerleave=e=>{if(!pts.size){hov=null;tip(null);awake=false;paint()}};
let ht=0;cv.addEventListener('wheel',e=>{if(!awake&&!e.ctrlKey){$('hint').hidden=false;clearTimeout(ht);ht=setTimeout(()=>$('hint').hidden=true,1200);return}e.preventDefault();zoom(Math.exp(-e.deltaY*(e.ctrlKey?.01:.0016)))},{passive:false});
cv.onkeydown=e=>{const m={ArrowLeft:[60,0],ArrowRight:[-60,0],ArrowUp:[0,60],ArrowDown:[0,-60]}[e.key];if(m)pan(...m);else if(e.key==='+'||e.key==='=')zoom(1.4);else if(e.key==='-')zoom(1/1.4);else return;e.preventDefault()};
new ResizeObserver(()=>{W=cv.clientWidth;H=cv.clientHeight;const d=devicePixelRatio||1;cv.width=W*d;cv.height=H*d;draw();line()}).observe(cv);
const [id,mo]=location.hash.slice(1).split('_'),j=M.months.indexOf(mo);if(j>=0)t=j;sel=all.find(q=>q.id===id)||shocks.find(q=>q.id===id&&(q.k='x'))||null;if(sel&&sel.k==='x'&&j<0)t=sel.i;
W=cv.clientWidth;H=cv.clientHeight;proj();sync();
document.fonts&&document.fonts.ready.then(paint);
window.DESK={chain(pts,at){chain={pts,at,u:calm?1:0};sel=null;if(t!==N-1){t=N-1;sync()}else info();const z=pts[at].loc,far=at?d3.geoDistance(z,pts[at-1].loc):1;fly(z,far<.005?k:far<.12?(globe?5:9):globe?1.05:1.6);if(!calm){const s=performance.now(),c0=chain;(function f(n){if(chain!==c0)return;c0.u=Math.min(1,Math.max(0,(n-s)/800));paint();if(c0.u<1)requestAnimationFrame(f)})(s)}},
 clear(){chain=null;paint()},news(l){news=l.map(q=>(q.k='n',q));paint()},go(p){chain=null;fly(p,globe?2:3)}};window.dispatchEvent(new Event('desk'));if(sel)window.onPlace&&onPlace();
})();
