const C='ntc-offline',M='ntc-map',CORE=['./','events.json','manifest.webmanifest','icon-192.png'],LIB='https://cdn.jsdelivr.net/npm/three@0.169.0/build/three.module.min.js',MAX=160;
self.addEventListener('install',e=>e.waitUntil(caches.open(C).then(c=>Promise.all([...CORE,LIB].map(u=>c.add(new Request(u,{cache:'reload'})).catch(()=>{})))).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.open(C).then(()=>self.clients.claim())));
const net=(r,ms)=>new Promise((ok,no)=>{const t=setTimeout(()=>no(Error('slow')),ms);fetch(r).then(q=>{clearTimeout(t);ok(q)},x=>{clearTimeout(t);no(x)})});
async function first(r,n,key,ms){const c=await caches.open(n);try{const q=await net(r,ms);if(q.status===200&&q.type!=='opaque')c.put(key,q.clone()).catch(()=>{});return q}catch(x){const o=await c.match(key,{ignoreVary:true});if(o)return o;return fetch(r)}}
async function trim(){const c=await caches.open(M),k=await c.keys();for(let i=0;i<k.length-MAX;i++)await c.delete(k[i])}
self.addEventListener('fetch',e=>{const r=e.request;if(r.method!=='GET'||r.headers.has('range'))return;const u=new URL(r.url);
 if(u.origin===location.origin){const nav=r.mode==='navigate',key=nav?new URL('./',self.registration.scope).href:u.origin+u.pathname;e.respondWith(first(r,C,key,nav?6000:20000));return}
 if(r.url===LIB){e.respondWith(caches.match(LIB).then(o=>o||fetch(r).then(q=>{const k=q.clone();if(q.ok)caches.open(C).then(c=>c.put(LIB,k));return q})));return}
 if(/(^|\.)openfreemap\.org$/.test(u.hostname)){e.respondWith(first(r,M,r.url,12000));if(Math.random()<.05)e.waitUntil(trim())}});
