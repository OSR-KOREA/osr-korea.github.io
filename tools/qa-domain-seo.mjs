import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const site='https://osr.co.kr';
const read=p=>fs.readFileSync(path.join(root,p),'utf8');
const xml=read('sitemap.xml');
const urls=[...xml.matchAll(/<loc>(https:\/\/osr\.co\.kr\/[^<]*)<\/loc>/g)].map(m=>m[1]);
const attr=(html,fragment)=>html.match(fragment)?.[1]||null;
const meta=(html,kind,name)=>attr(html,new RegExp('<meta\\s+'+(kind==='property'?'property':'name')+'="'+name.replace(':','\\:')+'"\\s+content="([^"]+)"','i'));
const canonical=html=>attr(html,/<link\s+rel="canonical"\s+href="([^"]+)"/i);
function checkImage(url){
 assert.ok(url?.startsWith(site+'/assets/'), 'Social image must be hosted on the OSR domain');
 const target=path.join(root,new URL(url).pathname);
 assert.ok(fs.existsSync(target),'Social image missing: '+url);
}
test('sitemap and robots use the production HTTPS domain',()=>{
 assert.ok(urls.length>=25,'Expected complete OSR sitemap');
 assert.equal(new Set(urls).size,urls.length,'Duplicate sitemap entries');
 assert.match(read('robots.txt'),/^Sitemap: https:\/\/osr\.co\.kr\/sitemap\.xml$/m);
});
for(const url of urls){
 const relative=new URL(url).pathname.replace(/^\//,'');
 test('canonical and social metadata '+relative,()=>{
  assert.ok(url.startsWith(site+'/'));
  assert.ok(relative===''||relative.endsWith('/'),'Sitemap path must have trailing slash');
  const file=path.join(root,relative,'index.html');
  const html=fs.readFileSync(file,'utf8');
  assert.equal(canonical(html),url,'Canonical URL should match sitemap');
  assert.equal(meta(html,'property','og:url'),url,'Open Graph URL should match sitemap');
  const ogImg=meta(html,'property','og:image');
  checkImage(ogImg);
  const twitterImg=meta(html,'name','twitter:image');
  assert.equal(twitterImg,ogImg,'Twitter image should match OG image');
  assert.ok(!/<meta\s+name="robots"\s+content="[^"]*noindex/i.test(html),'Sitemap page marked noindex');
 });
}
for(const url of urls){
 const relative=new URL(url).pathname.replace(/^\//,'');
 test('static footer contact matches approved OSR role and mail route '+relative,()=>{
  const html=read(path.join(relative,'index.html'));
  const footer=html.match(/<div class="osr-footer-info">([\s\S]*?)<\/div>/)?.[1];
  assert.ok(footer,'Missing static contact footer');
  assert.match(footer,/<small>대외 소통 담당: 조상일 전문위원<\/small>/);
  assert.match(footer,/<a class="osr-contact-email" href="\/contact\/#email-inquiry">/);
  assert.match(footer,/<a href="\/contact\/">연구·교육 협력 안내<\/a>/);
  assert.doesNotMatch(footer,/조상일 강사|온라인 접수 상태는 문의 페이지 참고/);
 });
}
test('dynamic post route is noindex and uses current version/contact details',()=>{
 const html=read('post/index.html');
 assert.equal(canonical(html),site+'/post/');
 assert.match(html,/<meta name="robots" content="noindex,follow">/);
 assert.match(html,/<small>대외 소통 담당: 조상일 전문위원<\/small>/);
 assert.match(html,/<a class="osr-contact-email" href="\/contact\/#email-inquiry">/);
 assert.match(html,/© 2026 Korean Outdoor Safety Research · V1\.8\.0/);
 assert.match(html,/src="\/portal\/post\.js\?v=20261206public2"/);
});
test('404 social metadata uses canonical domain, but must not be indexed',()=>{
 const html=read('404.html');
 assert.equal(meta(html,'property','og:url'),site+'/404.html');
 const image=meta(html,'property','og:image');
 checkImage(image);
 assert.equal(meta(html,'name','twitter:image'),image);
 assert.match(html,/<meta\s+name="robots"\s+content="noindex,follow"/i);
 assert.ok(!urls.includes(site+'/404.html'));
 // RE:CARE remains a separately hosted app, not an obsolete OSR canonical URL.
 assert.match(html,/href="https:\/\/osr-korea\.github\.io\/RECARE\/"/);
});

test('retired safety menu redirects discovery to unified research library',()=>{ const html=read('safety/index.html'); assert.equal(canonical(html),site+'/library/'); assert.match(html,/<meta name="robots" content="noindex,follow">/); assert.ok(!urls.includes(site+'/safety/')); assert.match(html,/href="\/library\/#safety-resources"/); for(const url of urls){const relative=new URL(url).pathname.replace(/^\//,''); const page=read(path.join(relative,'index.html')); const nav=page.match(/<nav\b[^>]*id="osr-site-menu"[^>]*>[\s\S]*?<\/nav>/)?.[0]; if(nav)assert.doesNotMatch(nav,/href="\/safety\//);}});
