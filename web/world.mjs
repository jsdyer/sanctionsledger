import {CA,UK,prepare,compare,choose,rank} from './world-model.mjs';
import {csv,format} from './shared.mjs';
const $=id=>document.getElementById(id);
const node=(tag,text,cls)=>{
  const e=document.createElement(tag);
  if(text!=null)e.textContent=text;
  if(cls)e.className=cls;
  return e;
};
const link=(name,href)=>{
  const e=node('a',name);e.href=href;e.rel='noreferrer';return e;
};
const day=e=>e.exported.slice(0,10);
const date=e=>new Date(e.exported).toLocaleDateString('en-CA',{month:'short',day:'numeric',year:'numeric',timeZone:'UTC'});
const percent=n=>n==null?'—':n>0&&n<0.1?'<0.1%':format(n)+'%';
const source=id=>'https://www.opensanctions.org/datasets/'+encodeURIComponent(id)+'/';
const editionURL=e=>'https://data.opensanctions.org/artifacts/sanctions/'+encodeURIComponent(e.version)+'/index.json';
const metricLabels={shared:'Shared records',a:'First list total',b:'Second list total',union:'Combined distinct count'};
const select=(id,rows,value)=>{
  $(id).replaceChildren(...rows.map(([key,text])=>new Option(text,key)));
  $(id).value=String(value);
};

export async function start(){
  const res=await fetch('./data/world.json');
  if(!res.ok)throw Error('Comparison unavailable');
  const {editions,sources,categories,checked_at}=await res.json();
  const samples=editions.map(prepare);
  const latest=samples.at(-1);
  const label=id=>sources[id].jurisdiction+' · '+sources[id].title;
  const fields=[['-1','All records'],...categories.map((n,i)=>[String(i),n])];
  const dateOptions=samples.map(e=>[day(e),date(e)]).reverse();
  let a,b,kind,edition;

  function chart(pair){
    const total=pair.union;
    const summary=node('strong',format(pair.shared));
    const fraction=total?percent(pair.similarity)+' of '+format(total)+' distinct records':'No records of this type in either list';
    $('pair-count').replaceChildren(node('span','Shared records'),summary,node('p',fraction));
    const data=[
      ['First only',pair.left,'left-count'],
      ['Both',pair.shared,'both-count'],
      ['Second only',pair.right,'right-count']
    ];
    $('partition').replaceChildren();
    $('breakdown').replaceChildren();
    for(const [name,n,cls] of data){
      const piece=node('span',null,cls);
      piece.style.width=(total?100*n/total:0)+'%';
      $('partition').append(piece);
      const item=node('div'),text=node('span',name);
      text.prepend(node('i',null,cls));
      item.append(text,node('strong',format(n)));
      $('breakdown').append(item);
    }
    const sourceLink=id=>link(sources[id].title,source(id));
    $('explain').replaceChildren(sourceLink(a),' · '+format(pair.a)+' records',node('br'),
      sourceLink(b),' · '+format(pair.b)+' records');
  }
  function historyRows(){
    return samples.map(e=>({date:day(e),e,pair:compare(e,a,b,kind)}));
  }
  function showSeries(){
    const field=$('measure').value;
    const points=historyRows().reverse(),present=points.filter(p=>p.pair);
    const max=Math.max(1,...present.map(p=>p.pair[field]));
    const first=present.at(-1),last=present[0];
    const delta=last.pair[field]-first.pair[field];
    $('change-summary').textContent=present.length<2?'One comparable edition so far.':
      metricLabels[field]+' '+(delta===0?'showed no net change':(delta>0?'rose':'fell')+' by '+format(Math.abs(delta)))+
      ' from '+date(first.e)+' to '+date(last.e)+'.';
    const list=$('series');
    list.replaceChildren(...points.map((p,index)=>{
      const button=node('button');
      const n=p.pair?.[field]??null;
      button.type='button';button.disabled=!p.pair;
      button.setAttribute('aria-pressed',String(p.e===edition));
      const track=node('span',null,'rail'),bar=node('i');
      bar.style.width=(100*n/max)+'%';track.append(bar);
      const amount=node('b',format(n));
      const before=points[index+1]?.pair?.[field];
      if(n!=null&&before!=null){
        const change=n-before;
        const delta=node('small',change===0?'No change':(change>0?'+':'')+format(change));
        amount.append(delta);
      }
      button.append(node('span',date(p.e)),track,amount);
      button.onclick=()=>{setEdition(p.e);$('series').querySelector('[aria-pressed=true]').focus({preventScroll:true});};
      return button;
    }));
    const current=list.querySelector('[aria-pressed=true]');
    if(current)list.scrollTop=current.offsetTop-list.offsetTop-list.clientHeight/2;
  }
  function ranked(){
    const q=$('find-list').value,sort=$('sort').value;
    const rows=rank(edition,sources,a,kind,q,sort);
    $('ranking-note').textContent=rows.length?
      'Compared with '+sources[a].title+' · '+rows.length+' other '+(rows.length===1?'list':'lists'):
      'No matching sources. Try a country, a publisher or part of a list name.';
    $('ranked').replaceChildren(...rows.map(row=>{
      const n=node('button');
      n.type='button';
      n.setAttribute('aria-pressed',String(row.second===b));
      const title=node('span',row.title);
      title.prepend(node('small',row.region));
      const score=node('b',percent(row.similarity));
      score.append(node('small',sort==='b'?format(row.b)+' in list':
        format(row.shared)+' shared of '+format(row.union)));
      n.append(title,score);
      n.onclick=()=>{
        b=row.second;
        render();
        $('right').focus({preventScroll:true});
        $('left').closest('.compare-controls').scrollIntoView({block:'start'});
      };
      return n;
    }));
    $('ranked').scrollTop=0;
  }
  function evidence(){
    $('publisher-links').replaceChildren(...[a,b].map((id,i)=>{
      const item=node('div');
      item.append(node('b',i?'Second list':'First list'),link(sources[id].title,source(id)),
        node('p',sources[id].publisher+' · '+sources[id].jurisdiction));
      return item;
    }));
    $('edition-source').replaceChildren(
      'Exported '+edition.exported.slice(0,16).replace('T',' ')+' UTC. '+format(edition.covered)+' of '+format(edition.rows)+
      ' records cite at least one included source. ',
      link('Source file details and checksum',editionURL(edition)),'.');
  }
  function permalink(){
    const params=new URLSearchParams({view:'world',first:a,second:b,date:day(edition)});
    if(kind>=0)params.set('type',categories[kind]);
    if($('measure').value!=='shared')params.set('metric',$('measure').value);
    $('pair-link').href='?'+params;
    if(new URLSearchParams(location.search).get('view')==='world'){
      history.replaceState(null,'','?'+params+location.hash);
      $('tab-world').href='?'+params;
    }
  }
  function render(){
    const ids=[...edition.ids].sort((l,r)=>label(l).localeCompare(label(r)));
    const choices=ids.map(id=>[id,label(id)]);
    select('left',choices,a);
    select('right',choices.filter(([id])=>id!==a),b);
    $('edition').value=day(edition);
    $('kind').value=String(kind);
    $('world-status').textContent=ids.length+' lists · '+new Set(ids.map(id=>sources[id].jurisdiction)).size+
      ' publisher jurisdictions · OpenSanctions · Checked '+checked_at.slice(0,10)+' UTC';
    chart(compare(edition,a,b,kind));
    evidence();ranked();showSeries();permalink();
    $('similar').disabled=!compare(edition,a,b,kind).a;
  }
  function setEdition(e){
    const prior=[a,b];
    edition=e;
    [a,b]=choose(e,a,b);
    render();
    if(prior[0]!==a||prior[1]!==b)$('world-status').textContent+=' · A list was unavailable for this edition. The selection has changed.';
  }
  function exportHistory(){
    const data=historyRows().map(({e,date,pair})=>({
      date,first:sources[a].title,second:sources[b].title,kind:categories[kind]??'All records',
      a:pair?.a,b:pair?.b,shared:pair?.shared,union:pair?.union,
      percent:pair?.similarity==null?'':pair.similarity.toFixed(2),
      version:e.version,source:editionURL(e),credit:'Adapted from OpenSanctions by CoolCode | CC BY-NC 4.0'
    }));
    const columns=['date','first','second','kind','a','b','shared','union','percent','version','source','credit']
      .map(key=>({key,label:({a:'First total',b:'Second total',percent:'Shared / union (%)'})[key]||key}));
    const file=URL.createObjectURL(new Blob([csv(data,columns)],{type:'text/csv;charset=utf-8'}));
    const aTag=link('CSV',file);
    aTag.download='opensanctions-comparison.csv';aTag.click();
    setTimeout(()=>URL.revokeObjectURL(file),1000);
  }
  $('left').onchange=()=>{
    const old=a;a=$('left').value;if(a===b)b=old;
    render();
  };
  $('right').onchange=()=>{b=$('right').value;render();};
  $('kind').onchange=()=>{kind=Number($('kind').value);render();};
  $('edition').onchange=()=>setEdition(samples.find(e=>day(e)===$('edition').value));
  $('swap').onclick=()=>{[a,b]=[b,a];render();};
  $('sort').onchange=$('find-list').oninput=ranked;
  $('measure').onchange=()=>{showSeries();permalink();};
  $('example').onclick=()=>{a=CA;b=UK;kind=-1;$('find-list').value='';setEdition(latest);};
  $('similar').onclick=()=>{
    const top=rank(edition,sources,a,kind,'','similarity')[0];
    if(top.shared)b=top.second;
    $('find-list').value='';$('sort').value='similarity';render();
    $('world-status').textContent+=top.shared?' · Highest overlap for this record type shown.':' · No shared records found with any other list for this type.';
  };
  $('random').onclick=()=>{
    const pairs=edition.shared.filter(row=>kind===-1||row[kind+2]>0);
    const [i,j]=pairs[Math.floor(Math.random()*pairs.length)]||[0,1];
    a=edition.ids[i];b=edition.ids[j];$('find-list').value='';
    if(!pairs.length)kind=-1;
    render();
  };
  $('world-csv').onclick=exportHistory;
  $('world-body').hidden=false;
  return params=>{
    a=params.get('first')||CA;
    b=params.get('second')||UK;
    kind=categories.indexOf(params.get('type'));
    select('kind',fields,kind);
    $('measure').value=Object.hasOwn(metricLabels,params.get('metric'))?params.get('metric'):'shared';
    const requested=params.get('date');
    const chosen=samples.find(e=>day(e)===requested)??latest;
    select('edition',dateOptions,day(chosen));
    setEdition(chosen);
    if(requested&&day(chosen)!==requested)$('world-status').textContent+=' · Requested date unavailable. Showing the latest edition.';
  };
}
