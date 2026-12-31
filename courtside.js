function courtside({a,b,sp,total,eloSp,ptsSp,sd}){
 const get=id=>document.getElementById(id);
 const names=[a,b].map(t=>sl(t.s)+' '+t.nm);
 const lean=n=>Math.abs(n)<.05?'even':names[+(n<0)]+' by '+Math.abs(n).toFixed(1);
 get('outlook').textContent='Elo favors '+lean(eloSp)+' · Scoring model favors '+lean(ptsSp)+'. Each includes your venue choice. The scoreboard above shows rounded averages.';
 const panel=get('broadcast');
 clearTimeout(panel.timer);panel.hidden=true;
 const settings=()=>[+get('paceMode').value,+get('paceMode').selectedOptions[0].dataset.three];
 function game(x,y){
  const [pace,three]=settings();
  const {sp:edge,total:sum}=project(x,y,segv('site'),segv('model'));
  const margin=edge*Math.sqrt(pace/100)+randn()*sd;
  const points=Math.max(Math.abs(margin)+60,sum*pace/100+randn()*16);
  const score=[Math.round((points+margin)/2),Math.round((points-margin)/2)];
  const periods=[score.slice()];
  while(score[0]===score[1]){
   const base=Math.max(4,Math.round(10+randn()*3)),bonus=1+Math.floor(Math.random()*7);
   const win=Math.random()<1/(1+Math.exp(-edge/5))?0:1;
   const extra=[base,base];extra[win]+=bonus;
   periods.push(extra);score.forEach((_,i)=>score[i]+=extra[i]);
  }
  return {score,periods,three,pace};
 }
 function plays(points,count,three){
  const events=[];
  while(points>0){
   const r=Math.random();
   const n=Math.min(points,Math.max(points-3*(count-events.length-1),r<.12?1:r<.12+three?3:2));
   events.push(n);points-=n;
  }
  while(events.length<count)events.push(0);
  for(let i=events.length-1;i;i--){const j=Math.floor(Math.random()*(i+1));[events[i],events[j]]=[events[j],events[i]]}
  return events;
 }
 function watch(){
  clearTimeout(panel.timer);panel.hidden=false;
  const {periods,three,pace}=game(a,b),feed=[],scores=[0,0];
  periods.forEach((pts,k)=>{
   const count=k?10:pace;
   const sides=pts.map(n=>plays(n,count,three));
   for(let i=0;i<count*2;i++){
    const team=i%2,n=sides[team][i>>1];scores[team]+=n;
    const fraction=(i+1)/(count*2);
    const secs=Math.ceil((k?300:2880)*(1-fraction)-1e-8);
    const left=k?secs:secs%720;
    const period=k?'OT '+k:'Q'+Math.ceil(4*fraction);
    const remaining=secs/2880;
    const odds=remaining?1/(1+Math.exp(-1.7*(scores[0]-scores[1]+sp*remaining)/(sd*Math.sqrt(remaining)))):scores[0]===scores[1]?.5:+(scores[0]>scores[1]);
    const call=['misses','makes a free throw','scores inside','hits a three'][n]||'scores';
    feed.push({score:scores.join(' – '),odds,text:period+' · '+Math.floor(left/60)+':'+String(left%60).padStart(2,'0')+' · '+names[team]+' '+call});
   }
  });
  let i=0,paused=false;
  function draw(){
   const f=feed[i],end=i===feed.length-1;
   get('liveScore').textContent=names[0]+'  '+f.score+'  '+names[1];
   get('call').textContent=(end?'FINAL · ':'')+f.text;
   get('chance').textContent=names[0]+' · estimated win chance '+Math.round(f.odds*100)+'%';
   get('trace').setAttribute('points',feed.slice(0,i+1).map((v,j)=>[400*j/(feed.length-1),80*(1-v.odds)].join(',')).join(' '));
   get('pauseGame').disabled=end;get('pauseGame').textContent=paused?'Resume':'Pause';
   if(!paused&&!end)panel.timer=setTimeout(()=>{i++;draw()},+get('speed').value);
  }
  get('pauseGame').onclick=()=>{clearTimeout(panel.timer);paused=!paused;draw()};
  get('finishGame').onclick=()=>{clearTimeout(panel.timer);i=feed.length-1;draw()};
  draw();
 }
 get('watchGame').onclick=watch;
 get('paceMode').onchange=()=>{clearTimeout(panel.timer);panel.hidden=true;get('resultsLog').textContent=''};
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
