import json, os, time
from pathlib import Path
from flask import Flask, request, jsonify, Response, stream_with_context
from flask_cors import CORS
from dotenv import load_dotenv
import requests
from jsonschema import Draft7Validator

load_dotenv(Path(__file__).with_name('.env'))
app = Flask(__name__)
CORS(app, origins=['chrome-extension://*'])
# MODELS = ['gemini-2.5-flash', 'gemini-2.5-flash-lite']
MODELS = ['gemini-3.5-flash-lite', 'gemini-3.6-flash']
API = 'https://generativelanguage.googleapis.com/v1beta/models/'
SCHEMA = {'type':'object','properties':{'alerts':{'type':'array','maxItems':10,'items':{'type':'object','properties':{'symbol':{'type':'string','minLength':1},'asset_type':{'type':'string','enum':['stock','gold','silver']},'condition':{'type':'string','enum':['above','below']},'target_price':{'type':'number','exclusiveMinimum':0},'currency':{'type':'string','enum':['INR']}},'required':['symbol','asset_type','condition','target_price','currency'],'additionalProperties':False}},'clarification':{'type':'string'}},'required':['alerts','clarification'],'additionalProperties':False}
SUMMARY_SCHEMA = {'type':'object','properties':{'summary':{'type':'string'},'highlights':{'type':'array','items':{'type':'string'},'maxItems':8},'cautions':{'type':'array','items':{'type':'string'},'maxItems':8}},'required':['summary','highlights','cautions'],'additionalProperties':False}

def model_ok(model): return model in MODELS

def call(model, prompt, schema, streaming=False):
    key = os.getenv('GEMINI_API_KEY','')
    if not key or key == 'PASTE_YOUR_KEY_HERE': raise ValueError('Set GEMINI_API_KEY in backend/.env')
    method = 'streamGenerateContent?alt=sse' if streaming else 'generateContent'
    url = API + model + ':' + method
    payload = {
        "contents": [
            {"role": "user", "parts": [{"text": prompt}]}
        ],
        "generationConfig": {
            "responseMimeType": "application/json",
            "responseJsonSchema": schema,
            "temperature": 0.1
        }
    }
    response = requests.post(url, headers={'x-goog-api-key':key}, json=payload, timeout=(15,100), stream=streaming)
    if not response.ok:
        try:
            error_details = response.json()
        except ValueError:
            error_details = response.text

        raise ValueError(
            f"Gemini API error {response.status_code}: {error_details}"
        )

    return response

def parse_response(obj):
    return ''.join(p.get('text','') for c in obj.get('candidates',[]) for p in c.get('content',{}).get('parts',[]))

def validate(text, schema):
    try: data = json.loads(text)
    except json.JSONDecodeError as e: return None, str(e)
    errors = sorted(Draft7Validator(schema).iter_errors(data), key=lambda e: str(e.path))
    if errors: return None, '; '.join(f'{list(e.path)}: {e.message}' for e in errors)
    return data, None

def run_validated(model, prompt, schema):
    started = time.perf_counter(); attempts = []; retry_note = ''
    for n in range(2):
        r = call(model, prompt + retry_note, schema)
        raw = r.json(); text = parse_response(raw)
        data, error = validate(text, schema)
        usage = raw.get('usageMetadata',{})
        attempts.append({'valid':error is None,'error':error,'input_tokens':usage.get('promptTokenCount',0),'output_tokens':usage.get('candidatesTokenCount',0),'total_tokens':usage.get('totalTokenCount',0)})
        if error is None: return {'ok':True,'data':data,'attempts':attempts,'latency_ms':round((time.perf_counter()-started)*1000)}
        retry_note = '\nYour previous output failed JSON schema validation. Error: '+error+'\nPrevious output: '+text[:4000]+'\nReturn a corrected JSON object only.'
    return {'ok':False,'error':'Invalid response after one retry','attempts':attempts,'latency_ms':round((time.perf_counter()-started)*1000)}

def alert_prompt(instruction):
    return ('Convert the user instruction into INR price alerts. Use symbols from the supplied text only; do not invent ticker mappings. '
            'For gold use symbol GOLD and for silver SILVER. For stocks use the exact stock name or ticker provided. '
            'If a required price, asset, or direction is missing or ambiguous, return an empty alerts array and a clarification question. '
            'Do not guess units (per gram, 10g, kg) or infer unstated prices. '
            'Only produce alerts for explicit numeric thresholds. Set clarification to empty string when unambiguous. '
            'Instruction: '+instruction)

def summary_prompt(items):
    return ('Summarize this watchlist using ONLY the supplied data. No live market access, no news, no causal claims or investment advice. '
            'Price and threshold are in INR; latest_price is a user-entered snapshot, not a verified live quote. '
            'If no previous price is available, do not claim a daily change. Highlight distance to thresholds where possible. '
            'Include a caution about stale/manual prices. Return JSON. Watchlist: '+json.dumps(items))

@app.get('/health')
def health(): return jsonify({'ok':True,'models':MODELS,'key_configured':bool(os.getenv('GEMINI_API_KEY'))})

@app.post('/alerts/parse')
def alerts():
    body=request.get_json(silent=True) or {}; model=body.get('model',MODELS[0]); text=body.get('text','')
    if not model_ok(model) or not isinstance(text,str) or not 1<=len(text)<=2000: return jsonify(error='Invalid model or instruction'),400
    try: return jsonify(run_validated(model,alert_prompt(text),SCHEMA))
    except Exception as e: return jsonify(error=str(e)),502

@app.post('/summary/stream')
def summary():
    body=request.get_json(silent=True) or {}; model=body.get('model',MODELS[0]); items=body.get('items',[])
    if not model_ok(model) or not isinstance(items,list) or len(items)>100: return jsonify(error='Invalid model or watchlist'),400
    prompt=summary_prompt(items)
    def generate():
        started=time.perf_counter(); full=''; first=None; usage={}
        try:
            with call(model,prompt,SUMMARY_SCHEMA,True) as r:
                for line in r.iter_lines(decode_unicode=True):
                    if not line or not line.startswith('data: '): continue
                    obj=json.loads(line[6:]); chunk=parse_response(obj)
                    usage=obj.get('usageMetadata',usage)
                    if chunk:
                        if first is None: first=round((time.perf_counter()-started)*1000)
                        full+=chunk
                        yield 'data: '+json.dumps({'type':'chunk','text':chunk})+'\n\n'
            data,error=validate(full,SUMMARY_SCHEMA); attempts=[{'valid':error is None,'error':error,'input_tokens':usage.get('promptTokenCount',0),'output_tokens':usage.get('candidatesTokenCount',0)}]
            if error:
                retry=run_validated(model,prompt+'\nPrevious invalid output: '+full[:4000]+'\nValidation error: '+error+'\nCorrect it.',SUMMARY_SCHEMA)
                attempts.extend(retry['attempts']); data=retry.get('data'); error=retry.get('error')
            yield 'data: '+json.dumps({'type':'done','ok':error is None,'data':data,'error':error,'attempts':attempts,'latency_ms':round((time.perf_counter()-started)*1000),'first_chunk_ms':first})+'\n\n'
        except Exception as e: yield 'data: '+json.dumps({'type':'error','error':str(e)})+'\n\n'
    return Response(stream_with_context(generate()),mimetype='text/event-stream',headers={'Cache-Control':'no-cache','X-Accel-Buffering':'no'})

@app.post('/evaluate')
def evaluate():
    body=request.get_json(silent=True) or {}; tasks=body.get('tasks',[])
    if not isinstance(tasks,list) or not 1<=len(tasks)<=30: return jsonify(error='Supply 1-30 tasks'),400
    results=[]
    for model in MODELS:
        for task in tasks:
            if not isinstance(task,dict) or not isinstance(task.get('text'),str): continue
            try:
                result=run_validated(model,alert_prompt(task['text']),SCHEMA)
                expected=task.get('expected'); actual=result.get('data',{}).get('alerts') if result['ok'] else None
                success=actual==expected if expected is not None else None
                results.append({'model':model,'task':task['text'],'success':success,**result})
            except Exception as e: results.append({'model':model,'task':task['text'],'ok':False,'error':str(e),'success':False})
    return jsonify(results=results)

if __name__=='__main__': app.run(host='127.0.0.1',port=8765,debug=False,threaded=True)
