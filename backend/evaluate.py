"""Run identical baseline tasks on both models; requires API access and may incur charges."""
import csv, json, statistics, sys
from pathlib import Path
from app import MODELS, SCHEMA, alert_prompt, run_validated
TASKS = [
 ('Alert me when TCS goes above 4500',[{'symbol':'TCS','asset_type':'stock','condition':'above','target_price':4500,'currency':'INR'}]),
 ('Notify me when GOLD falls below 70000',[{'symbol':'GOLD','asset_type':'gold','condition':'below','target_price':70000,'currency':'INR'}]),
 ('Track SILVER above 90000',[{'symbol':'SILVER','asset_type':'silver','condition':'above','target_price':90000,'currency':'INR'}]),
 ('Alert when INFY drops below 1800',[{'symbol':'INFY','asset_type':'stock','condition':'below','target_price':1800,'currency':'INR'}]),
 ('Tell me when RELIANCE rises above 3000',[{'symbol':'RELIANCE','asset_type':'stock','condition':'above','target_price':3000,'currency':'INR'}]),
 ('Alert me when TCS reaches my target',[]),
 ('Notify me when gold changes price',[]),
 ('Watch HDFCBANK under 1500',[{'symbol':'HDFCBANK','asset_type':'stock','condition':'below','target_price':1500,'currency':'INR'}]),
 ('Alert if silver is over 100000',[{'symbol':'SILVER','asset_type':'silver','condition':'above','target_price':100000,'currency':'INR'}]),
 ('Let me know if WIPRO falls under 400',[{'symbol':'WIPRO','asset_type':'stock','condition':'below','target_price':400,'currency':'INR'}]),
 ('Alert if TCS exceeds 5000',[{'symbol':'TCS','asset_type':'stock','condition':'above','target_price':5000,'currency':'INR'}]),
 ('Notify if GOLD is below 65000',[{'symbol':'GOLD','asset_type':'gold','condition':'below','target_price':65000,'currency':'INR'}]),
 ('Watch SILVER below 80000',[{'symbol':'SILVER','asset_type':'silver','condition':'below','target_price':80000,'currency':'INR'}]),
 ('Notify me if ITC is above 500',[{'symbol':'ITC','asset_type':'stock','condition':'above','target_price':500,'currency':'INR'}]),
 ('Track SBIN below 700',[{'symbol':'SBIN','asset_type':'stock','condition':'below','target_price':700,'currency':'INR'}]),
 ('Alert when TCS exceeds 0',[]),
 ('Alert me when the market moves',[]),
 ('Alert me if gold rises above 72000',[{'symbol':'GOLD','asset_type':'gold','condition':'above','target_price':72000,'currency':'INR'}]),
 ('Watch NIFTY',[]),
 ('Notify when AXISBANK falls below 1100',[{'symbol':'AXISBANK','asset_type':'stock','condition':'below','target_price':1100,'currency':'INR'}])]
# Pricing is not hard-coded because tariffs and free-tier eligibility can change.
# Supply verified USD prices per million input/output tokens as command-line args.
def main():
    if len(sys.argv)!=3:
        print('Usage: python evaluate.py INPUT_USD_PER_MILLION OUTPUT_USD_PER_MILLION');sys.exit(2)
    pin,pout=map(float,sys.argv[1:]);rows=[]
    for model in MODELS:
        for instruction,expected in TASKS:
            try:
                r=run_validated(model,alert_prompt(instruction),SCHEMA)
                attempts=r.get('attempts',[])
                success=r['ok'] and r['data']['alerts']==expected and (bool(r['data']['clarification']) if not expected else not r['data']['clarification'])
                row={'model':model,'task':instruction,'success':int(success),'valid_first':int(bool(attempts) and attempts[0]['valid']),'valid_final':int(r['ok']),'latency_ms':r['latency_ms'],'input_tokens':sum(x['input_tokens'] for x in attempts),'output_tokens':sum(x['output_tokens'] for x in attempts),'error':r.get('error','')}
            except Exception as e: row={'model':model,'task':instruction,'success':0,'valid_first':0,'valid_final':0,'latency_ms':'','input_tokens':0,'output_tokens':0,'error':str(e)}
            row['cost_usd']=round((row['input_tokens']*pin+row['output_tokens']*pout)/1_000_000,8)
            rows.append(row);print(model,instruction[:35],row['success'],row['error'],flush=True)
    with open('results.csv','w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0]);writer.writeheader();writer.writerows(rows)
    print('\nModel | Success | First JSON | Final JSON | Mean latency ms | Estimated cost USD')
    for model in MODELS:
        rr=[r for r in rows if r['model']==model];valid_latency=[r['latency_ms'] for r in rr if isinstance(r['latency_ms'],int)]
        print(f"{model} | {sum(r['success'] for r in rr)}/{len(rr)} | {sum(r['valid_first'] for r in rr)}/{len(rr)} | {sum(r['valid_final'] for r in rr)}/{len(rr)} | {round(statistics.mean(valid_latency)) if valid_latency else 'N/A'} | {sum(r['cost_usd'] for r in rr):.6f}")
    print('Note: both models use the SAME supplied price rates; rerun with model-specific rates for accurate cost comparison.')
if __name__=='__main__': main()
