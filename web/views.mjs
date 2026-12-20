const $ = id => document.getElementById(id);
let selected, worldReady;
const canadaURL = new URL('./', location.href);
let worldURL = new URL('?view=world', location.href);

async function activate() {
  const world=new URLSearchParams(location.search).get('view')==='world';
  if(world) worldURL=new URL(location.href);
  $('canada').hidden=world;
  $('world').hidden=!world;
  for(const id of ['canada','world']){
    const tab=$('tab-'+id);
    if(id===(world?'world':'canada'))tab.setAttribute('aria-current','page');
    else tab.removeAttribute('aria-current');
  }
  const target=world?'world-method':'method';
  document.querySelector('header nav a').href='#'+target;
  document.querySelector('.skip').href=world?'#left':'#explorer';
  selected=world;
  if(!world){
    await import('./app.mjs?v=ledger');
    return;
  }
  try{
    worldReady ??= import('./world.mjs').then(m=>m.start());
    const restore=await worldReady;
    if(selected)restore(new URLSearchParams(location.search));
  }catch{
    worldReady=null;
    $('world-status').textContent='The saved comparison could not load. Try Compare world lists again.';
  }
}
for(const id of ['canada','world']){
  $('tab-'+id).addEventListener('click',event=>{
    if(event.metaKey||event.ctrlKey||event.shiftKey||event.altKey||event.button!==0)return;
    event.preventDefault();
    if(selected===(id==='world')&&worldReady)return;
    if(selected)worldURL=new URL(location.href);
    const url=id==='world'?worldURL:canadaURL;
    if(url.href!==location.href)history.pushState(null,'',url);
    activate();
  });
}
addEventListener('popstate',activate);
activate();
