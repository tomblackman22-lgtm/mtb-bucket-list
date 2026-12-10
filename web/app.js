const LAND=/*DATA:LAND*/null;
const V=/*DATA:V*/null;
const PI=/*DATA:PI*/null;
const HUBS=/*DATA:HUBS*/null;
const LOCAL=/*DATA:LOCAL*/null;
const ORIGIN=/*DATA:ORIGIN*/null;
const TIERS=[
 {k:"Bucket list",g:"black",d:"Double black · 9+/10, plan a trip round it"},
 {k:"Must ride",g:"red",d:"Red · 8+/10"},
 {k:"Worth the trip",g:"blue",d:"Blue · 7+/10"},
 {k:"Good if passing",g:"green",d:"Green · 6+/10"},
 {k:"Local spot",g:"white",d:"White · under 6, a local lap"},
 {k:"Closed",g:"closed",d:"Closed or events only"}];
const TRIPS=/*DATA:TRIPS*/null;
const TRIPSHORT=/*DATA:TRIPSHORT*/null;
const BOUNDS={UK:[[50.0,-8.2],[58.8,1.8]],Europe:[[36.0,-10.0],[62.5,24.0]],All:[[28.0,-18.0],[63.5,24.0]]};
const tierOf=v=>v.act?v.tier:"Closed";
const css=n=>getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const fmt=m=>m==null?"—":(Math.floor(m/60)?Math.floor(m/60)+"h ":"")+String(m%60).padStart(Math.floor(m/60)?2:1,"0")+"m";
const esc=s=>String(s??"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const state={reg:"All",tiers:new Set(TIERS.map(t=>t.k)),trips:new Set(TRIPS),fit:"",type:"",ctrys:new Set(),hire:"",abil:"",mode:"",q:"",drive:900,sel:null,pis:true};

function gradeSVG(g,size,sel,mate){
  const s=size,h=s/2,pad=sel?6:(mate?4:2),W=s+pad*2,c=W/2;
  let shape,extra="";
  const ring=sel?`<circle cx="${c}" cy="${c}" r="${h+4}" fill="none" stroke="${css('--accent')}" stroke-width="3"/>`:mate?`<circle cx="${c}" cy="${c}" r="${h+3}" fill="none" stroke="${css('--accent')}" stroke-width="1.6" stroke-dasharray="2 2"/>`:"";
  if(g==="black"){const r=h;shape=`<path d="M${c} ${c-r} L${c+r} ${c} L${c} ${c+r} L${c-r} ${c} Z" fill="${css('--g-black')}" stroke="${css('--g-black-ring')}" stroke-width="1.8"/>`;
    extra=`<path d="M${c} ${c-r*0.42} L${c+r*0.42} ${c} L${c} ${c+r*0.42} L${c-r*0.42} ${c} Z" fill="#E0B43C"/>`;}
  else if(g==="closed"){const st=css('--g-closed');shape=`<circle cx="${c}" cy="${c}" r="${h-1}" fill="none" stroke="${st}" stroke-width="2" stroke-dasharray="3 2"/>`;
    extra=`<path d="M${c-h*0.4} ${c-h*0.4} L${c+h*0.4} ${c+h*0.4} M${c+h*0.4} ${c-h*0.4} L${c-h*0.4} ${c+h*0.4}" stroke="${st}" stroke-width="1.8"/>`;}
  else{shape=`<circle cx="${c}" cy="${c}" r="${h-0.5}" fill="${css('--g-'+g)}" stroke="${g==="white"?css('--g-white-ring'):"#FFFFFF"}" stroke-width="1.6"/>`;}
  return {html:`<svg width="${W}" height="${W}" viewBox="0 0 ${W} ${W}" aria-hidden="true">${ring}${shape}${extra}</svg>`,W};
}
function piSVG(size,sel){const W=size+(sel?8:0),c=W/2,r=size/2;
  return `<svg width="${W}" height="${W}" viewBox="0 0 ${W} ${W}" aria-hidden="true">${sel?`<circle cx="${c}" cy="${c}" r="${r+3.5}" fill="none" stroke="${css('--pi')}" stroke-width="2.5"/>`:""}<rect x="${c-r}" y="${c-r}" width="${size}" height="${size}" rx="4" fill="${css('--pi')}" stroke="#fff" stroke-width="1.5"/><path d="M${c-r*0.55} ${c+r*0.45} V${c-r*0.35} M${c-r*0.55} ${c+r*0.1} H${c+r*0.55} V${c+r*0.45} M${c-r*0.2} ${c-r*0.1} H${c+r*0.4}" stroke="${css('--pi-ink')}" stroke-width="1.6" fill="none" stroke-linecap="round"/></svg>`;}
const SIZE={"Bucket list":22,"Must ride":16,"Worth the trip":13,"Good if passing":11,"Local spot":9,"Closed":11};
const gOf=k=>TIERS.find(t=>t.k===k).g;
function icon(v,sel,mate){const k=tierOf(v);const {html,W}=gradeSVG(gOf(k),SIZE[k],sel,mate);return L.divIcon({className:"pin",html,iconSize:[W,W],iconAnchor:[W/2,W/2]});}
function piIcon(sel){const W=16+(sel?8:0);return L.divIcon({className:"pin",html:piSVG(16,sel),iconSize:[W,W],iconAnchor:[W/2,W/2]});}

const map=L.map("map",{minZoom:4,maxZoom:15,zoomSnap:0.5});
map.attributionControl.setPrefix('<a href="https://leafletjs.com">Leaflet</a>');
const isDark=()=>matchMedia("(prefers-color-scheme: dark)").matches;
let tiles,tilesFailed=false;
function drawTiles(){if(tiles)tiles.remove();if(tilesFailed)return;
  // Standard OSM tiles (no API key). Dark mode re-tones them with a CSS filter (see app.css).
  tiles=L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png",{maxZoom:19,className:"osm",
    attribution:'© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'}).addTo(map);
  let errs=0;tiles.on("tileerror",()=>{if(++errs===6){tilesFailed=true;tiles.remove();drawLand();map.attributionControl.addAttribution("Coastline © Natural Earth");}});}
map.setMaxBounds([[24,-30],[74,40]]);
let landLayer;
function drawLand(){if(landLayer)landLayer.remove();
  landLayer=L.geoJSON(LAND,{interactive:false,style:f=>({color:css('--coast'),weight:0.8,fillColor:f.properties.uk?css('--land-uk'):css('--land'),fillOpacity:1})}).addTo(map);landLayer.bringToBack();}
drawTiles();
const originIcon=()=>L.divIcon({className:"pin",iconSize:[26,26],iconAnchor:[13,13],html:`<svg width="26" height="26" viewBox="0 0 26 26" aria-hidden="true"><circle cx="13" cy="13" r="12" fill="${css('--accent')}" stroke="#fff" stroke-width="2"/><text x="13" y="17.6" text-anchor="middle" font-size="13" font-weight="700" font-family="sans-serif" fill="${css('--accent-ink')}">P</text></svg>`});
const originPin=L.marker([ORIGIN.lat,ORIGIN.lon],{icon:originIcon(),zIndexOffset:2000,keyboard:false}).bindTooltip("Start · "+ORIGIN.start,{direction:"top",offset:[0,-12]}).addTo(map);

const markers=new Map();
const zOrder={"Bucket list":900,"Must ride":700,"Worth the trip":500,"Good if passing":300,"Local spot":100,"Closed":0};
V.forEach(v=>{const m=L.marker([v.lat,v.lon],{icon:icon(v,false,false),zIndexOffset:zOrder[tierOf(v)],title:v.n,alt:v.n,riseOnHover:true});
  m.bindTooltip(`${esc(v.n)}<br><span style="font-weight:400">${esc(tierOf(v))}${v.act?" · "+fmt(v.mins)+(v.mode==="Fly & hire"?" ✈":""):""}</span>`,{direction:"top",offset:[0,-8]});
  m.on("click",()=>select(v.n,false));markers.set(v.n,m);});
const piLayer=L.layerGroup().addTo(map);const piMarkers=new Map();
PI.forEach(p=>{const m=L.marker([p.lat,p.lon],{icon:piIcon(false),zIndexOffset:1200,title:p.n,alt:p.n});
  m.bindTooltip(`${esc(p.n)}<br><span style="font-weight:400">${esc(p.near)}</span>`,{direction:"top",offset:[0,-8]});
  m.on("click",()=>selectPI(p.n));piMarkers.set(p.n,m);piLayer.addLayer(m);});
const piInfo=new Map(PI.map(p=>{const hv=V.filter(v=>v.hub===p.hub);const c={};hv.forEach(v=>c[v.ctry]=(c[v.ctry]||0)+1);
  const ctry=Object.keys(c).sort((a,b)=>c[b]-c[a])[0]||"";return [p.n,{reg:(HUBS[p.hub]||{}).reg||(hv[0]||{}).reg||"UK",ctry}];}));
function updatePI(){piMarkers.forEach((m,n)=>{const i=piInfo.get(n);const ok=(state.reg==="All"||i.reg===state.reg)&&(!state.ctrys.size||state.ctrys.has(i.ctry));
  if(ok){if(!piLayer.hasLayer(m))piLayer.addLayer(m)}else if(piLayer.hasLayer(m))piLayer.removeLayer(m);});}

// controls
const keyEl=document.getElementById("key");
TIERS.forEach(t=>{const b=document.createElement("button");b.type="button";b.setAttribute("aria-pressed","true");b.dataset.k=t.k;
  b.innerHTML=`<span style="display:grid;place-items:center">${gradeSVG(t.g,Math.min(SIZE[t.k]+2,20),false,false).html}</span><span class="nm">${t.k}<span class="ds">${t.d}</span></span><span class="ct"></span>`;
  b.onclick=()=>{state.tiers.has(t.k)?state.tiers.delete(t.k):state.tiers.add(t.k);b.setAttribute("aria-pressed",state.tiers.has(t.k));update();};keyEl.appendChild(b);});
const piKey=document.createElement("button");piKey.type="button";piKey.setAttribute("aria-pressed","true");
piKey.innerHTML=`<span style="display:grid;place-items:center">${piSVG(16,false)}</span><span class="nm">Premier Inn<span class="ds">Purple · suggested base for a trip hub</span></span><span class="ct">${PI.length}</span>`;
piKey.onclick=()=>togglePI();keyEl.appendChild(piKey);
function togglePI(){state.pis=!state.pis;piKey.setAttribute("aria-pressed",state.pis);document.getElementById("piBtn").setAttribute("aria-pressed",state.pis);
  if(state.pis)piLayer.addTo(map);else piLayer.remove();}
document.getElementById("piBtn").onclick=togglePI;
const app=document.getElementById("app");
document.getElementById("filtBtn").onclick=e=>{const on=app.classList.toggle("nofilters");e.currentTarget.setAttribute("aria-pressed",!on);setTimeout(()=>map.invalidateSize(),50);};
document.querySelectorAll(".seg button").forEach(b=>b.onclick=()=>{state.reg=b.dataset.reg;document.querySelectorAll(".seg button").forEach(x=>x.setAttribute("aria-pressed",x===b));
  state.ctrys.clear();fillCountries();map.fitBounds(BOUNDS[state.reg]);update();});
const tripsEl=document.getElementById("trips");
TRIPS.forEach(t=>{const b=document.createElement("button");b.type="button";b.className="chip";b.textContent=TRIPSHORT[t];b.setAttribute("aria-pressed","true");b.dataset.t=t;
  b.onclick=()=>{state.trips.has(t)?state.trips.delete(t):state.trips.add(t);b.setAttribute("aria-pressed",state.trips.has(t));update();};tripsEl.appendChild(b);});
const typeSel=document.getElementById("type"),ctryEl=document.getElementById("ctryChips");
[...new Set(V.map(v=>v.type))].sort().forEach(t=>{const o=document.createElement("option");o.textContent=t;typeSel.appendChild(o);});
function fillCountries(){
  const cnt={};V.filter(v=>v.act&&(state.reg==="All"||v.reg===state.reg)).forEach(v=>cnt[v.ctry]=(cnt[v.ctry]||0)+1);
  const list=Object.keys(cnt).sort((a,b)=>cnt[b]-cnt[a]||a.localeCompare(b));
  ctryEl.innerHTML="";
  const all=document.createElement("button");all.type="button";all.className="chip";all.textContent="All";all.setAttribute("aria-pressed",state.ctrys.size===0);
  all.onclick=()=>{state.ctrys.clear();fillCountries();map.fitBounds(BOUNDS[state.reg]);update();};ctryEl.appendChild(all);
  list.forEach(c=>{const b=document.createElement("button");b.type="button";b.className="chip";b.setAttribute("aria-pressed",state.ctrys.has(c));
    b.innerHTML=`${esc(c)}<span class="n">${cnt[c]}</span>`;
    b.onclick=()=>{state.ctrys.has(c)?state.ctrys.delete(c):state.ctrys.add(c);fillCountries();fitToCountries();update();};ctryEl.appendChild(b);});
}
function fitToCountries(){if(!state.ctrys.size){map.fitBounds(BOUNDS[state.reg]);return;}
  const pts=V.filter(v=>v.act&&state.ctrys.has(v.ctry)).map(v=>[v.lat,v.lon]);if(pts.length)map.fitBounds(L.latLngBounds(pts).pad(0.15),{maxZoom:8});}
fillCountries();
const bind=(id,k)=>document.getElementById(id).onchange=e=>{state[k]=e.target.value;update();};
bind("fit","fit");bind("type","type");bind("hire","hire");bind("abil","abil");bind("mode","mode");
document.getElementById("q").oninput=e=>{state.q=e.target.value.trim().toLowerCase();update();};
const drive=document.getElementById("drive"),driveOut=document.getElementById("driveOut");
drive.oninput=()=>{state.drive=+drive.value;driveOut.textContent=state.drive>=900?"Any":"Up to "+fmt(state.drive);update();};
document.getElementById("reset").onclick=()=>{
  Object.assign(state,{tiers:new Set(TIERS.map(t=>t.k)),trips:new Set(TRIPS),fit:"",type:"",ctrys:new Set(),hire:"",abil:"",mode:"",q:"",drive:900});
  keyEl.querySelectorAll("button[data-k]").forEach(b=>b.setAttribute("aria-pressed","true"));tripsEl.querySelectorAll("button").forEach(b=>b.setAttribute("aria-pressed","true"));
  ["q","fit","type","hire","abil","mode"].forEach(id=>document.getElementById(id).value="");drive.value=900;driveOut.textContent="Any";update();};

function passes(v){
  if(state.reg!=="All"&&v.reg!==state.reg)return false;
  if(!state.tiers.has(tierOf(v)))return false;
  if(v.act&&!state.trips.has(v.trip))return false;
  if(state.fit&&v.fit!==state.fit)return false;
  if(state.type&&v.type!==state.type)return false;
  if(state.ctrys.size&&!state.ctrys.has(v.ctry))return false;
  if(state.mode&&v.mode!==state.mode)return false;
  if(state.hire==="Y"&&v.hire!=="Y")return false;
  if(state.hire==="YN"&&!(v.hire==="Y"||v.hire==="Nearby"))return false;
  if(state.hire==="E"&&v.ehire!=="Y")return false;
  const [,gg,bb,rr,kk]=v.tr;
  if(state.abil==="easy"&&!(((gg||0)+(bb||0))>=2))return false;
  if(state.abil==="hard"&&!(((rr||0)+(kk||0))>=4))return false;
  if(state.drive<900&&(v.mins==null||v.mins>state.drive))return false;
  if(state.q&&!(v.n+" "+v.area+" "+v.hub+" "+v.ctry).toLowerCase().includes(state.q))return false;
  return true;
}
const listEl=document.getElementById("list");
function update(){updatePI();
  const inReg=V.filter(v=>state.reg==="All"||v.reg===state.reg);
  const cnt={};inReg.forEach(v=>{const k=tierOf(v);cnt[k]=(cnt[k]||0)+1});
  keyEl.querySelectorAll("button[data-k]").forEach(b=>b.querySelector(".ct").textContent=cnt[b.dataset.k]||0);
  const shown=V.filter(passes);const set=new Set(shown.map(v=>v.n));
  markers.forEach((m,n)=>{if(set.has(n)){if(!map.hasLayer(m))m.addTo(map)}else if(map.hasLayer(m))m.remove();});
  document.getElementById("nShown").textContent=shown.length;
  const nT=(state.trips.size<4)+(state.drive<900)+(!!state.mode);document.getElementById("onTravel").textContent=nT?nT+" on":"";
  const nV=[state.type,state.hire,state.abil,state.fit].filter(Boolean).length;document.getElementById("onCtry").textContent=state.ctrys.size?state.ctrys.size+" on":"";document.getElementById("onVenue").textContent=nV?nV+" on":"";
  const sorted=[...shown].sort((a,b)=>(a.act?a.rk:9999)-(b.act?b.rk:9999)||b.sc-a.sc);
  listEl.innerHTML=sorted.length?"":`<li class="empty">No venues match. Try widening the filters.</li>`;
  sorted.forEach(v=>{const li=document.createElement("li");const b=document.createElement("button");b.type="button";
    b.innerHTML=`<span class="rk">${v.act?"#"+v.rk:"—"}</span><span style="display:grid;place-items:center">${gradeSVG(gOf(tierOf(v)),12,false,false).html}</span><span class="t">${esc(v.n)}<span class="m">${esc(v.hub)}${v.reg==="Europe"?" · "+esc(v.ctry):""}</span></span><span class="d">${v.act?fmt(v.mins):esc(v.st)}${v.act&&v.mode==="Fly & hire"?'<span class="fl">✈ fly & hire</span>':""}</span>`;
    if(state.sel===v.n)b.classList.add("on");b.onclick=()=>select(v.n,true);li.appendChild(b);listEl.appendChild(li);});
}

const card=document.getElementById("card");
function clearSel(){state.sel=null;markers.forEach((m,n)=>{const x=V.find(y=>y.n===n);m.setIcon(icon(x,false,false));m.setZIndexOffset(zOrder[tierOf(x)]);});
  piMarkers.forEach(m=>m.setIcon(piIcon(false)));}
function select(name,fly){
  clearSel();if(window.__locReset)window.__locReset();if(!name){card.hidden=true;update();return;}
  state.sel=name;const v=V.find(x=>x.n===name);
  markers.forEach((m,n)=>{const x=V.find(y=>y.n===n);const mate=x.hub===v.hub&&n!==name;if(n===name||mate){m.setIcon(icon(x,n===name,mate));m.setZIndexOffset(n===name?3000:1500);}});
  if(v.pi&&piMarkers.has(v.pi))piMarkers.get(v.pi).setIcon(piIcon(true));
  if(fly)map.flyTo([v.lat,v.lon],Math.max(map.getZoom(),8),{duration:0.8});
  renderCard(v);update();
}
function selectPI(name){clearSel();const p=PI.find(x=>x.n===name);piMarkers.get(name).setIcon(piIcon(true));
  const near=V.filter(v=>v.act&&v.hub===p.hub).sort((a,b)=>a.rk-b.rk).slice(0,6);
  near.forEach(v=>{const m=markers.get(v.n);m.setIcon(icon(v,false,true));m.setZIndexOffset(1500);});
  const h=HUBS[p.hub];
  card.innerHTML=`<div class="top"><button class="x" type="button" aria-label="Close">×</button><span class="badge pi">Premier Inn</span><h2>${esc(p.n)}</h2><div class="where">${esc(p.addr)}</div></div>
  <div class="body"><div class="blk"><div class="lab">Closest riding</div><div>${esc(p.near)}</div></div>
  ${h?`<div class="blk"><div class="lab">Trip hub · ${esc(p.hub)}</div><div class="itin">${esc(h.itin)}</div></div>`:""}
  ${near.length?`<div class="blk"><div class="lab">Venues in this hub</div><div class="pairs">${near.map(v=>`<button type="button" data-p="${esc(v.n)}">${esc(v.n)}</button>`).join("")}</div></div>`:""}
  <a class="go pi" href="${esc(p.url)}" target="_blank" rel="noopener">Book on premierinn.com ↗</a></div>`;
  card.hidden=false;card.scrollTop=0;if(innerWidth<=820)document.querySelector('.mapwrap').scrollIntoView({behavior:'smooth',block:'start'});card.querySelector(".x").onclick=()=>select(null);
  card.querySelectorAll("[data-p]").forEach(b=>b.onclick=()=>select(b.dataset.p,true));}
function trailsHTML(v){const [t,gg,bb,rr,kk,oo]=v.tr;if(t==null&&gg==null)return `<div class="fine">No trail count published – ${v.type==="Natural riding"?"natural bridleway network":"check the venue site"}.</div>`;
  const parts=[["Green",gg,"--g-green"],["Blue",bb,"--g-blue"],["Red",rr,"--g-red"],["Black",kk,"--g-black"],["Other",oo,"--g-closed"]].filter(p=>p[1]);
  const sum=parts.reduce((a,p)=>a+p[1],0);
  const bar=sum?`<div class="bar">${parts.map(p=>`<span style="flex:${p[1]};background:var(${p[2]})" title="${p[1]} ${p[0]}"></span>`).join("")}</div>`:"";
  const legend=sum?`<div class="bars">${parts.map(p=>`<span><i style="background:var(${p[2]})"></i>${p[1]} ${p[0].toLowerCase()}</span>`).join("")}</div>`:`<div class="fine">No grade split published.</div>`;
  const basis=v.basis==="Trailforks"?"Trailforks count – crowd-sourced segments, bigger than official loop counts":v.basis?v.basis+" count":"";
  return `<div><b style="font:700 20px var(--display)">${t??sum} trails</b>${basis?` <span class="fine">· ${esc(basis)}</span>`:""}</div>${bar}${legend}`;}
const yn=(x)=>`<span class="yn ${x==="?"?"Q":x}">${x==="Nearby"?"NEARBY":x==="?"?"?":x==="Y"?"YES":"NO"}</span>`;
function renderCard(v){
  const k=tierOf(v),{html}=gradeSVG(gOf(k),14,false,false);
  const pairs=(v.pair&&v.pair!=="—")?v.pair.split(", ").filter(p=>V.some(x=>x.n===p)):[];
  const h=HUBS[v.hub];const pi=v.pi?PI.find(p=>p.n===v.pi):null;
  const drv=v.dmin!=null?`<div class="${v.mode==="Drive"?"used drive":""}"><b>Drive</b><span>${fmt(v.dmin)} · ${v.mi} mi${v.reg==="Europe"?" via Eurotunnel":""}${v.ferry?" + ferry":""}${v.mode==="Drive"?" · used for ranking":""}</span></div>`:`<div><b>Drive</b><span>Not practical – fly</span></div>`;
  const fly=v.fmin!=null?`<div class="${v.mode==="Fly & hire"?"used":""}"><b>Fly & hire</b><span>${fmt(v.fmin)} door-to-door · ${esc(v.ap)}${v.mode==="Fly & hire"?" · used for ranking":""}</span></div>`:"";
  card.innerHTML=`
  <div class="top"><button class="x" type="button" aria-label="Close">×</button>
    <span class="badge">${html}${esc(k==="Closed"?v.st:k)}</span><h2>${esc(v.n)}</h2><div class="where">${esc(v.area)} · ${esc(v.ctry)}</div></div>
  <div class="stats">
    <div class="stat"><b>${v.act?"#"+v.rk:"—"}</b><span>Visit rank</span></div>
    <div class="stat"><b>${v.sc||"—"}</b><span>Score /10</span></div>
    <div class="stat"><b>${fmt(v.mins)}</b><span>${v.mode==="Fly & hire"?"Fly & hire":"Drive"}, one way</span></div>
    <div class="stat"><b style="font-size:16px;line-height:1.1">${esc(v.act?TRIPSHORT[v.trip]:"—")}</b><span>Trip length</span></div>
  </div>
  <div class="body">
    <p class="desc">${esc(v.desc)}</p>
    <div class="blk"><div class="lab">Trails</div>${trailsHTML(v)}</div>
    <div class="blk"><div class="lab">Getting there</div><div class="trav">${drv}${fly}</div></div>
    <dl>
      <dt>Bike hire</dt><dd>${yn(v.hire||"?")} e-bike ${yn(v.ehire||"?")}${v.hnote?"<br>"+esc(v.hnote):""}</dd>
      <dt>Type</dt><dd>${esc(v.type)}</dd>
      <dt>Best for</dt><dd>${esc(v.best)}</dd>
      <dt>Uplift</dt><dd>${esc(v.up)}</dd>
      <dt>E-MTB</dt><dd>${v.fit?`<span class="fit ${v.fit}">${v.fit}</span>`:""}${esc(v.ebp)}</dd>
      <dt>Cost</dt><dd>${esc(v.cost)}</dd>
      <dt>Open</dt><dd>${esc(v.days)}</dd>
      <dt>Status</dt><dd>${esc(v.st)}</dd>
      ${v.orig?`<dt>Original list rating</dt><dd>${v.orig}/5 (original list)</dd>`:""}
    </dl>
    ${h?`<div class="blk"><div class="lab">Trip plan · ${esc(v.hub)} (hub #${h.rank})</div><div class="itin">${esc(h.itin)}</div></div>`:""}
    ${(pairs.length||pi)?`<div class="blk"><div class="lab">Pair with · stay at</div><div class="pairs">${pairs.map(p=>`<button type="button" data-p="${esc(p)}">${esc(p)}</button>`).join("")}${pi?`<button type="button" class="pib" data-pi="${esc(pi.n)}">🛏 ${esc(pi.n)}</button>`:""}</div></div>`:""}
    ${v.link?`<a class="go" href="${esc(v.link)}" target="_blank" rel="noopener">Venue info ↗</a>`:""}
    <p class="fine">Times are one way. Drive includes a 15% traffic buffer; fly & hire = to airport + check-in + flight + hire car + transfer. ${v.approx?"Map pin is approximate. ":""}Check hire and uplift days before booking.</p>
  </div>`;
  card.hidden=false;card.scrollTop=0;
  card.querySelector(".x").onclick=()=>select(null);
  card.querySelectorAll("[data-p]").forEach(b=>b.onclick=()=>select(b.dataset.p,true));
  card.querySelectorAll("[data-pi]").forEach(b=>b.onclick=()=>{const p=PI.find(x=>x.n===b.dataset.pi);if(!state.pis)togglePI();map.flyTo([p.lat,p.lon],Math.max(map.getZoom(),9),{duration:0.8});selectPI(p.n);});
}
document.addEventListener("keydown",e=>{if(e.key==="Escape")select(null);});
map.on("click",()=>{if(!card.hidden)select(null);});
const recolour=()=>{if(tilesFailed)drawLand();else drawTiles();originPin.setIcon(originIcon());const s=state.sel;select(s,false);
  keyEl.querySelectorAll("button[data-k]").forEach(b=>{const t=TIERS.find(x=>x.k===b.dataset.k);b.firstElementChild.innerHTML=gradeSVG(t.g,Math.min(SIZE[t.k]+2,20),false,false).html;});
  piKey.firstElementChild.innerHTML=piSVG(16,false);if(locBtn.getAttribute('aria-pressed')==='true')drawLocal();poiMarkers.forEach(m=>m.setIcon(poiIcon()));piMarkers.forEach(m=>m.setIcon(piIcon(false)));};
matchMedia("(prefers-color-scheme: dark)").addEventListener?.("change",recolour);
new MutationObserver(recolour).observe(document.documentElement,{attributes:true,attributeFilter:["data-theme"]});
/* ---------- Local routes ---------- */
const locLayer=L.layerGroup(),locCtx=L.layerGroup();const locLines=new Map();let locSel=null;
const PLACES=/*DATA:PLACES*/null;
const POIS=/*DATA:POIS*/null;
PLACES.forEach(([n,a,b])=>locCtx.addLayer(L.marker([a,b],{interactive:false,keyboard:false,icon:L.divIcon({className:"vlab",html:n,iconSize:null,iconAnchor:[0,0]})})));
const poiIcon=()=>L.divIcon({className:"pin",iconSize:[12,12],iconAnchor:[6,6],html:`<svg width="12" height="12" aria-hidden="true"><rect x="1.5" y="1.5" width="9" height="9" transform="rotate(45 6 6)" fill="${css('--panel')}" stroke="${css('--loc')}" stroke-width="2"/></svg>`});
const poiMarkers=POIS.map(([n,a,b])=>{const m=L.marker([a,b],{icon:poiIcon(),title:n,zIndexOffset:2500}).bindTooltip(n,{direction:"top",offset:[0,-6]});locCtx.addLayer(m);return m;});
function runs(r){const out=[];let cur=null;r.pts.forEach((p,i)=>{const f=r.nw[i];if(!cur||cur.f!==f){const prev=cur?cur.pts[cur.pts.length-1]:null;cur={f,pts:prev?[prev]:[]};out.push(cur);}cur.pts.push([p[0],p[1]]);});return out;}
function styleFor(sel,any,dash){return sel?{color:css('--loc'),weight:6,opacity:1,dashArray:dash?"2 9":null,lineCap:"round"}:{color:css('--loc'),weight:any?2.5:3.5,opacity:any?.35:.8,dashArray:dash?"1 7":null,lineCap:"round"};}
function drawLocal(){locLayer.clearLayers();locLines.clear();
  LOCAL.forEach(r=>{const sel=locSel===r.id;const grp=[];
    if(sel)grp.push(L.polyline(r.pts.map(p=>[p[0],p[1]]),{color:css('--panel'),weight:10,opacity:.95,interactive:false}));
    runs(r).forEach(x=>grp.push(L.polyline(x.pts,styleFor(sel,!!locSel,x.f))));
    const g=L.featureGroup(grp).bindTooltip(`${r.n} · ${r.mi} mi`,{sticky:true});g.on("click",e=>{L.DomEvent.stopPropagation(e);selectLocal(r.id);});
    locLines.set(r.id,g);locLayer.addLayer(g);});
  if(locSel)locLines.get(locSel).bringToFront();}
const locBtn=document.getElementById("locBtn"),locDet=document.getElementById("locDet");
function showLocal(on,fit){locBtn.setAttribute("aria-pressed",on);locKey.setAttribute("aria-pressed",on);
  if(on){locLayer.addTo(map);locCtx.addTo(map);drawLocal();if(fit)map.flyToBounds(L.latLngBounds(LOCAL.flatMap(r=>r.pts.map(p=>[p[0],p[1]]))).pad(0.05),{duration:0.8});}
  else{locLayer.remove();locCtx.remove();if(locSel){locSel=null;card.hidden=true;}}}
locBtn.onclick=()=>{const on=locBtn.getAttribute("aria-pressed")!=="true";showLocal(on,on);if(on)locDet.open=true;};
const locKey=document.createElement("button");locKey.type="button";locKey.setAttribute("aria-pressed","false");
locKey.innerHTML=`<span style="display:grid;place-items:center"><svg width="22" height="8" aria-hidden="true"><line x1="1" y1="4" x2="21" y2="4" stroke="var(--loc)" stroke-width="4" stroke-linecap="round"/></svg></span><span class="nm">Local routes<span class="ds">Orange · loops from ${esc(ORIGIN.start)}, ${Math.floor(Math.min(...LOCAL.map(r=>r.mi)))}–${Math.ceil(Math.max(...LOCAL.map(r=>r.mi)))} mi</span></span><span class="ct">${LOCAL.length}</span>`;
locKey.onclick=()=>{const on=locKey.getAttribute("aria-pressed")!=="true";showLocal(on,on);};keyEl.appendChild(locKey);
const locList=document.getElementById("locList");
LOCAL.forEach(r=>{const li=document.createElement("li");const b=document.createElement("button");b.type="button";b.dataset.id=r.id;
  b.innerHTML=`<span class="mi">${r.mi}<small>miles</small></span><span><span class="t">${esc(r.n)}</span><span class="m">${esc(r.tag)} · ↑${r.asc} m · ~${r.hrs} h</span></span><span class="nw ${r.new?"n":"k"}">${r.new?r.new+"% new":"Ridden"}</span>`;
  b.onclick=()=>selectLocal(r.id);li.appendChild(b);locList.appendChild(li);});
function profile(r){const W=340,H=90,pl=24,pb=14;let cum=0;const xs=[0];for(let i=1;i<r.pts.length;i++){const a=r.pts[i-1],b=r.pts[i];cum+=map.distance([a[0],a[1]],[b[0],b[1]]);xs.push(cum);}
  const mx=Math.max(...r.pts.map(p=>p[2]),60),X=d=>pl+(W-pl-4)*d/cum,Y=z=>4+(H-pb-4)*(1-z/mx);
  const line=r.pts.map((p,i)=>`${i?"L":"M"}${X(xs[i]).toFixed(1)} ${Y(p[2]).toFixed(1)}`).join("");
  const ticks=[];for(let m=5;m<cum/1609.34;m+=5)ticks.push(`<text x="${X(m*1609.34)}" y="${H-2}" text-anchor="middle">${m} mi</text>`);
  return `<svg class="prof" viewBox="0 0 ${W} ${H}" role="img" aria-label="Elevation profile, high point ${r.hi} m"><path class="ar" d="${line}L${X(cum)} ${Y(0)}L${X(0)} ${Y(0)}Z"/><path class="ln" d="${line}"/><text x="0" y="${Y(mx)+8}">${Math.round(mx)}m</text><text x="0" y="${Y(0)}">0</text>${ticks.join("")}</svg>`;}
function selectLocal(id){clearSel();locSel=id;if(locBtn.getAttribute("aria-pressed")!=="true")showLocal(true,false);drawLocal();
  locList.querySelectorAll("button").forEach(b=>b.classList.toggle("on",b.dataset.id===id));
  const r=LOCAL.find(x=>x.id===id);map.flyToBounds(locLines.get(id).getBounds().pad(0.08),{duration:0.8,paddingTopLeft:[0,0],paddingBottomRight:[innerWidth>820?390:0,0]});
  card.innerHTML=`<div class="top"><span class="badge loc">Local route · ${esc(r.lvl)}</span><h2>${esc(r.n)}</h2><div class="where">${esc(r.tag)} · from ${esc(ORIGIN.start)}</div><button class="x" type="button" aria-label="Close">×</button></div>
  <div class="stats"><div class="stat"><b>${r.mi}</b><span>miles</span></div><div class="stat"><b>${r.asc}</b><span>m climbing</span></div><div class="stat"><b>~${r.hrs}h</b><span>riding time</span></div><div class="stat"><b>${r.new?r.new+"%":"0%"}</b><span>planned, not ridden</span></div></div>
  <div class="body"><p class="desc">${esc(r.why)}</p>
  <div class="blk"><div class="lab">Elevation</div>${profile(r)}</div>
  <div class="blk"><div class="lab">Route</div><ol class="secs">${r.sec.map(x=>`<li>${esc(x)}</li>`).join("")}</ol></div>
  <div class="itin"><b>Watch for:</b> ${esc(r.warn)}</div>
  <div class="legend2"><span><i></i>Ridden (recorded GPS)</span><span><i class="d"></i>Planned with an MTB router (OSM)</span></div>
  <a class="go loc" href="gpx/${r.id}.gpx" download="${r.id}.gpx">Download GPX</a>
  <p class="fine">E-bikes can use bridleways, byways and permissive cycle trails, but not footpaths. Climbing is estimated from recorded GPS altitude and router data (±15%). Riding time assumes an e-MTB pace of about 11 mph.</p></div>`;
  card.hidden=false;card.scrollTop=0;if(innerWidth<=820)document.querySelector('.mapwrap').scrollIntoView({behavior:'smooth',block:'start'});
  card.querySelector(".x").onclick=()=>{locSel=null;card.hidden=true;drawLocal();locList.querySelectorAll("button").forEach(b=>b.classList.remove("on"));};}
window.__locReset=()=>{if(!locSel)return;locSel=null;drawLocal();locList.querySelectorAll('button').forEach(b=>b.classList.remove('on'));};
map.on("zoomend",()=>{const z=map.getZoom();document.querySelectorAll(".vlab").forEach(e=>e.style.display=z>=11?"":"none");});
map.fitBounds(BOUNDS.All);
update();
