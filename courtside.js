function courtside({a,b,sp,total,eloSp,ptsSp,sd,colors}){
 const get=id=>document.getElementById(id);
 const names=[a,b].map(t=>sl(t.s)+' '+t.nm);
 const lean=n=>Math.abs(n)<.05?'even':names[+(n<0)]+' by '+Math.abs(n).toFixed(1);
 get('outlook').textContent='Elo favors '+lean(eloSp)+' · Scoring model favors '+lean(ptsSp)+'. Each includes your venue choice. The scoreboard above shows rounded averages.';
 const settings=()=>[+get('paceMode').value,+get('paceMode').selectedOptions[0].dataset.three];
 function game(x,y){
  const [pace]=settings();
  const {sp:edge,total:sum}=project(x,y,segv('site'),segv('model'));
  const margin=edge*Math.sqrt(pace/100)+randn()*sd;
  const points=Math.max(Math.abs(margin)+60,sum*pace/100+randn()*16);
  const score=[Math.round((points+margin)/2),Math.round((points-margin)/2)];
  while(score[0]===score[1]){
   const base=Math.max(4,Math.round(10+randn()*3)),bonus=1+Math.floor(Math.random()*7);
   const win=Math.random()<1/(1+Math.exp(-edge/5))?0:1;
   const extra=[base,base];extra[win]+=bonus;
   score.forEach((_,i)=>score[i]+=extra[i]);
  }
  return {score};
 }
 // the game itself is played by the shared /live-game.js
 const live=()=>{const [pace,three]=settings(),own=get('paceMode').selectedOptions[0].dataset.era;
  window.LiveGame&&LiveGame.setup({sport:'basketball',full:[a.nm,b.nm],years:[a.s,b.s],labels:[sl(a.s),sl(b.s)],colors,sp:sp*Math.sqrt(pace/100),total:total*pace/100,sd,tsd:16,pace,three:own?null:three})};
 live();
 get('paceMode').onchange=()=>{live();get('resultsLog').textContent=''};
 const log=get('resultsLog');log.textContent='';
 function series(x,y){
  const wins=[0,0],games=[];
  while(Math.max(...wins)<4){
   const {score}=game(x,y);wins[+(score[1]>score[0])]++;
   games.push(score.join('–'));
  }
  const champ=wins[0]===4?x:y;
  const row=document.createElement('p');
  row.textContent=sl(x.s)+' '+x.nm+' vs '+sl(y.s)+' '+y.nm+' · '+games.join(', ')+' · '+champ.nm+' wins 4–'+Math.min(...wins);
  log.append(row);return champ;
 }
 get('seriesGame').onclick=()=>{log.textContent='';series(a,b)};
 get('bracketGame').onclick=()=>{
  log.textContent='';
  let pool=Object.values(SX).filter(x=>x.g>0).sort((x,y)=>y.eloEnd-x.eloEnd).slice(0,+get('fieldSize').value);
  while(pool.length>1){
   const h=document.createElement('h3');h.textContent=pool.length===2?'Finals':'Round of '+pool.length;log.append(h);
   const next=[];for(let i=0;i<pool.length/2;i++)next.push(series(pool[i],pool[pool.length-1-i]));
   pool=next;
  }
 };
}
