(()=>{
const $=id=>document.getElementById(id), API='http://127.0.0.1:8765';
const status=s=>$('aiStatus').textContent=s;
const text=(tag,value)=>{const e=document.createElement(tag);e.textContent=value;return e;};
$('aiParse').addEventListener('click',async()=>{
 const instruction=$('aiInstruction').value.trim();if(!instruction)return status('Enter an instruction.');
 status('Interpreting...');$('aiProposals').replaceChildren();
 try{
 const r=await fetch(API+'/alerts/parse',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text:instruction,model:$('aiModel').value})});
 const result=await r.json();if(!r.ok||!result.ok)throw Error(result.error||'Validation failed');
 const proposed=result.data.alerts, converted=[];
 for(const a of proposed){
  let kind,symbol,label;
  if(a.asset_type==='gold'){kind='spot';symbol='XAU';label='Gold spot · ₹/g';}
  else if(a.asset_type==='silver'){kind='spot';symbol='XAG';label='Silver spot · ₹/kg';}
  else {kind='stock';symbol=a.symbol.toUpperCase();label=symbol;}
  if(kind==='stock'&&!/^[A-Z0-9&_-]+\.(NS|BO)$/.test(symbol)){throw Error(`Ticker ${symbol} needs .NS or .BO. Please specify the exchange in your instruction.`);}
  converted.push({id:crypto.randomUUID(),kind,symbol,label,target:a.target_price,direction:a.condition,enabled:true,triggered:false,lastPrice:null,lastTime:null,error:''});
 }
 const box=$('aiProposals');if(result.data.clarification)box.append(text('p',result.data.clarification));
 for(const a of converted)box.append(text('p',`${a.label}: ${a.direction} ₹${a.target}`));
 if(converted.length){const btn=text('button','Confirm and save '+converted.length+' alert(s)');btn.addEventListener('click',async()=>{const {alerts=[]}=await chrome.storage.local.get('alerts');alerts.push(...converted);await chrome.storage.local.set({alerts});box.replaceChildren();status('Saved. Refreshing quotes...');chrome.runtime.sendMessage({type:'refresh'},()=>{location.reload();});});box.append(btn);}
 status(`Schema validated in ${result.attempts.length} attempt(s), ${result.latency_ms} ms.`);
 }catch(e){status(e.message);}
});
$('aiSummary').addEventListener('click',async()=>{
 const {alerts=[]}=await chrome.storage.local.get('alerts');if(!alerts.length)return status('Add an alert first.');
 const items=alerts.map(a=>({symbol:a.symbol,asset_type:a.kind==='stock'?'stock':a.symbol==='XAU'?'gold':'silver',condition:a.direction,target_price:a.target,currency:'INR',latest_price:Number.isFinite(a.lastPrice)?a.lastPrice:null,last_time:a.lastTime||null,quote_error:a.error||''}));
 $('aiStream').textContent='';$('aiResult').replaceChildren();status('Streaming...');$('aiSummary').disabled=true;
 try{const r=await fetch(API+'/summary/stream',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({model:$('aiModel').value,items})});if(!r.ok)throw Error(await r.text());
 const reader=r.body.getReader(),decoder=new TextDecoder();let buffer='';
 while(true){const {done,value}=await reader.read();if(done)break;buffer+=decoder.decode(value,{stream:true});let pos;while((pos=buffer.indexOf('\n\n'))>=0){const event=buffer.slice(0,pos);buffer=buffer.slice(pos+2);for(const line of event.split('\n')){if(!line.startsWith('data: '))continue;const msg=JSON.parse(line.slice(6));if(msg.type==='chunk')$('aiStream').textContent+=msg.text;if(msg.type==='error')throw Error(msg.error);if(msg.type==='done'){if(!msg.ok)throw Error(msg.error||'Invalid JSON');const box=$('aiResult'),d=msg.data;box.append(text('p',d.summary));for(const x of d.highlights)box.append(text('p','• '+x));for(const x of d.cautions)box.append(text('p','Caution: '+x));status(`Validated; first chunk ${msg.first_chunk_ms} ms, total ${msg.latency_ms} ms; attempts ${msg.attempts.length}.`);}}}}
 }catch(e){status(e.message);}finally{$('aiSummary').disabled=false;}
});
})();
