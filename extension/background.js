import {getPrice} from './prices.js';
const ALARM='pricewatch-check';
async function ensureAlarm(){const {interval=10}=await chrome.storage.local.get('interval');const period=[5,10,15,30,60].includes(Number(interval))?Number(interval):10;const existing=await chrome.alarms.get(ALARM);if(!existing||existing.periodInMinutes!==period){await chrome.alarms.clear(ALARM);await chrome.alarms.create(ALARM,{periodInMinutes:period});}}
async function check(){const {alerts=[]}=await chrome.storage.local.get('alerts');let changed=false;const quotes=new Map();
for(const a of alerts){if(!a.enabled)continue;
try{const key=a.kind+':'+a.symbol;let q=quotes.get(key);if(!q){q=await getPrice(a);quotes.set(key,q)}
a.lastPrice=q.price;a.lastTime=q.time;a.lastCheck=new Date().toISOString();a.source=q.source;a.error='';
const crossed=a.direction==='above'?q.price>=a.target:q.price<=a.target;
// Fire once on first observation at target; rearm only after returning to safe side.
if(crossed&&!a.triggered){a.triggered=true;await chrome.notifications.create('pw-'+a.id+'-'+Date.now(),{type:'basic',iconUrl:'icon.png',title:'PriceWatch: '+a.label,message:`${a.direction==='above'?'Above':'Below'} ₹${a.target.toLocaleString('en-IN')}. Latest: ₹${q.price.toLocaleString('en-IN',{maximumFractionDigits:2})}`});}
if(!crossed)a.triggered=false;
}catch(e){a.error=String(e.message||e);a.lastCheck=new Date().toISOString();}changed=true;
}
if(changed)await chrome.storage.local.set({alerts});}
chrome.runtime.onInstalled.addListener(()=>{ensureAlarm();});chrome.runtime.onStartup.addListener(()=>{ensureAlarm();});chrome.alarms.onAlarm.addListener(a=>{if(a.name===ALARM)check();});
chrome.runtime.onMessage.addListener((msg,sender,reply)=>{if(msg.type==='refresh'){check().then(()=>reply({ok:true})).catch(e=>reply({error:e.message}));return true;}if(msg.type==='reschedule'){ensureAlarm().then(()=>reply({ok:true}));return true;}if(msg.type==='test'){chrome.notifications.create('pw-test-'+Date.now(),{type:'basic',iconUrl:'icon.png',title:'PriceWatch test',message:'Notifications are enabled.'}).then(()=>reply({ok:true})).catch(e=>reply({error:e.message}));return true;}});
ensureAlarm();
