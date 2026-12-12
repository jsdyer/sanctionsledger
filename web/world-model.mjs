export const CA='ca_dfatd_sema_sanctions', UK='gb_fcdo_sanctions';
export const fold=s=>String(s).normalize('NFD').replace(/\p{M}/gu,'').trim().toLowerCase();

export function prepare(edition){
  const ids=Object.keys(edition.counts);
  const pairs=new Map();
  for(const [i,j,...counts] of edition.shared){
    const a=ids[i],b=ids[j];
    if(!a||!b||a===b)throw Error('Invalid source indices');
    pairs.set(a+'|'+b,counts);
    pairs.set(b+'|'+a,counts);
  }
  return {...edition,ids,pairs};
}

export function compare(edition,first,second,kind=-1){
  if(!edition.ids.includes(first)||!edition.ids.includes(second)||first===second)return null;
  const count=values=>kind<0?values.reduce((a,b)=>a+b,0):(values[kind]??0);
  const a=count(edition.counts[first]),b=count(edition.counts[second]);
  const shared=count(edition.pairs.get(first+'|'+second)??[]);
  const union=a+b-shared;
  if(shared<0||shared>Math.min(a,b))throw Error('Invalid overlap');
  return {first,second,a,b,shared,union,left:a-shared,right:b-shared,
    similarity:union?100*shared/union:null};
}

export function rank(edition,sources,first,kind,query,sort){
  const terms=fold(query).split(/\s+/);
  const rows=[];
  for(const other of edition.ids){
    const s=sources[other];
    const index=fold([s.title,s.jurisdiction,s.publisher,other].join(' '));
    if(other!==first&&terms.every(t=>index.includes(t))){
      rows.push({...compare(edition,first,other,kind),region:s.jurisdiction,title:s.title});
    }
  }
  return rows.sort((x,y)=>(sort==='region'?0:(y[sort]??-1)-(x[sort]??-1))||
    (sort==='region'?0:y.shared-x.shared)||x.region.localeCompare(y.region)||x.title.localeCompare(y.title));
}

export function choose(edition,a,b){
  const valid=id=>edition.ids.includes(id);
  const left=valid(a)?a:valid(CA)?CA:edition.ids[0];
  const right=[b,UK,...edition.ids].find(id=>valid(id)&&id!==left);
  return [left,right];
}
