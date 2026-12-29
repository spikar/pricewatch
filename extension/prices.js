const TROY_GRAMS = 31.1034768;
async function getJson(url) {
  const controller = new AbortController(); const timer = setTimeout(() => controller.abort(), 12000);
  try { const r = await fetch(url, {signal:controller.signal, cache:'no-store'}); if (!r.ok) throw Error(`HTTP ${r.status}`); return await r.json(); }
  finally {clearTimeout(timer)}
}
async function yahoo(symbol) {
  const d=await getJson(`https://query1.finance.yahoo.com/v8/finance/chart/${encodeURIComponent(symbol)}?interval=1m&range=1d`);
  const result=d?.chart?.result?.[0]; const m=result?.meta;
  const price=Number(m?.regularMarketPrice); if(!Number.isFinite(price)||price<=0) throw Error('No valid Yahoo quote');
  const time=m?.regularMarketTime ? new Date(m.regularMarketTime*1000).toISOString() : null;
  return {price,currency:m.currency||'INR',time,source:'Yahoo Finance (unofficial)'};
}
export async function getPrice(item) {
  if(item.kind==='stock') return yahoo(item.symbol);
  if(item.kind==='mcx') throw Error('MCX feed not configured: no verified free futures data source. No substitute quote used.');
  if(item.kind!=='spot') throw Error('Unsupported instrument');
  const metal=item.symbol==='XAG'?'XAG':'XAU';
  const d=await getJson(`https://api.gold-api.com/price/${metal}/INR`);
  if(d.currency!=='INR') throw Error('Metal API did not return INR; cannot safely convert');
  const ounce=Number(d.price); if(!Number.isFinite(ounce)||ounce<=0) throw Error('Invalid metal price');
  return {price:metal==='XAU'?ounce/TROY_GRAMS:ounce*1000/TROY_GRAMS,currency:'INR',time:d.updatedAt||null,source:'Gold API (indicative spot; INR/g gold, INR/kg silver)'};
}
