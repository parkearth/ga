const el=id=>document.getElementById(id);
const law=el('law'),version=el('version'),other=el('other');
const add=(box,tag,value)=>{const n=document.createElement(tag);n.textContent=value;box.append(n);return n};
function link(box,title,url){
 if(!url||!url.startsWith('https://laws.gov.taipei/'))return;
 const a=add(box,'a',title);a.href=url;a.target='_blank';a.rel='noopener';box.append('　');
}
function sources(v,label){
 const box=add(el('links'),'details','');add(box,'summary',label+' '+v.date+' 官方原文及附件');
 link(box,'官方條文',v.source);
 for(const f of v.attachments||[])link(box,f.name,f.url);
}
function show(){
 const versions=laws[law.value].versions,v=versions[version.value],b=other.value===''?null:versions[other.value];
 el('links').replaceChildren();sources(v,'查閱版本');if(b)sources(b,'比較版本');
 const out=el('out');out.replaceChildren();
 if(v.attachment_only||b?.attachment_only){el('count').textContent='此版本以附件收錄，請開啟上方官方原件核對。';return}
 const q=el('query').value.trim().replace(/\s/g,'');
 const article=q.match(/^(?:第)?(\d+)(?:條)?(?:[之-](\d+))?$/);
 let count=0;
 for(const n of new Set([...Object.keys(v.articles),...Object.keys(b?.articles||{})])){
  const current=v.articles[n]||'',previous=b?.articles[n]||'';
  if(b&&current===previous)continue;
  if(article?n!==article.slice(1).filter(Boolean).join('-'):!(current+previous).replace(/\s/g,'').includes(q))continue;
  const card=add(out,'article','');add(card,'h2','第'+n.split('-')[0]+'條'+(n.includes('-')?'之'+n.split('-')[1]:''));
  if(b){add(card,'strong',b.date);add(card,'pre',previous||'此版無本條');add(card,'strong',v.date)}
  add(card,'pre',current||'此版無本條');count++;
 }
 el('count').textContent=count+(b?' 條符合條件的差異':' 條符合條件的條文');
}
function reset(){
 version.replaceChildren();other.replaceChildren(new Option('僅查閱',''));
 laws[law.value].versions.forEach((v,i)=>{version.add(new Option(v.date,i));other.add(new Option(v.date,i))});show();
}
for(const [id,l] of Object.entries(laws))law.add(new Option(l.name,id));
law.onchange=reset;version.onchange=other.onchange=show;el('form').onsubmit=e=>{e.preventDefault();show()};reset();
