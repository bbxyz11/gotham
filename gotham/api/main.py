"""GOTHAM Intelligence Platform — Vercel Serverless Backend"""
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import httpx
import json
import os
from datetime import datetime, timedelta

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# --- CACHE ---
CACHE = {}

def cget(k):
    if k in CACHE:
        e = CACHE[k]
        if datetime.now().timestamp() - e["t"] < e["ttl"]:
            return e["d"]
    return None

def cset(k, d, ttl=86400):
    CACHE[k] = {"d": d, "t": datetime.now().timestamp(), "ttl": ttl}

# --- WORLD BANK ---
INDICATORS = {
    "gdp":"NY.GDP.MKTP.CD","gdp_pc":"NY.GDP.PCAP.CD","inflation":"FP.CPI.TOTL.ZG",
    "unemployment":"SL.UEM.TOTL.ZS","mil_pct":"MS.MIL.XPND.GD.ZS","mil_usd":"MS.MIL.XPND.CD",
    "debt":"GC.DOD.TOTL.GD.ZS","population":"SP.POP.TOTL","exports":"NE.EXP.GNFS.ZS",
    "imports":"NE.IMP.GNFS.ZS","co2_pc":"EN.ATM.CO2E.PC","health_spend":"SH.XPD.CHEX.GD.ZS",
    "life_exp":"SP.DYN.LE00.IN","migration":"SM.POP.NETM","internet":"IT.NET.USER.ZS",
    "renewable":"EG.ELC.RNEW.ZS","fdi":"BX.KLT.DINV.WD.GD.ZS",
}
IND_NAMES = {
    "gdp":"PKB (USD)","gdp_pc":"PKB per capita","inflation":"Inflacja (%)","unemployment":"Bezrobocie (%)",
    "mil_pct":"Wyd. wojskowe (% PKB)","mil_usd":"Wyd. wojskowe (USD)","debt":"Dług (% PKB)",
    "population":"Populacja","exports":"Eksport (% PKB)","imports":"Import (% PKB)",
    "co2_pc":"CO2/capita (t)","health_spend":"Wyd. zdrowie (% PKB)","life_exp":"Śr. dł. życia",
    "migration":"Migracja netto","internet":"Internet (%)","renewable":"Energia odnaw. (%)","fdi":"FDI (% PKB)",
}

async def wb_fetch(country, ind_key, years=10):
    ck = f"wb:{country}:{ind_key}"
    c = cget(ck)
    if c is not None: return c
    code = INDICATORS.get(ind_key)
    if not code: return []
    url = f"https://api.worldbank.org/v2/country/{country}/indicator/{code}"
    async with httpx.AsyncClient(timeout=15) as cl:
        r = await cl.get(url, params={"format":"json","per_page":years,"date":f"{2025-years}:2024"})
    if r.status_code != 200: return []
    d = r.json()
    if not d or len(d) < 2 or not d[1]: return []
    res = sorted([{"year":int(x["date"]),"value":x["value"],"country":country} for x in d[1] if x["value"] is not None], key=lambda x:x["year"])
    cset(ck, res)
    return res

# --- THREAT ENGINE ---
THREATS = {
    "military":{"kw":["wojsk","militar","zbrojeni","obron","army","nato","inwazj","konflikt","rakiet","flot","atak","wojna","eskalacj","mobilizacj","sił zbroj","granicy","czołg","operacj"],"ind":["mil_pct","mil_usd","gdp","population"],"lb":"MILITARNE","ic":"⚔️"},
    "economic":{"kw":["ekonom","inflacj","recesj","pkb","gdp","dług","kryzys fin","bezroboc","walut","sankcj","cen","stopy procent","budżet","deficyt"],"ind":["gdp","gdp_pc","inflation","unemployment","debt"],"lb":"EKONOMICZNE","ic":"💰"},
    "cyber":{"kw":["cyber","hack","chip","półprzewod","internet","ai ","technolog","5g"],"ind":["gdp","gdp_pc","internet"],"lb":"CYBER","ic":"💻"},
    "climate":{"kw":["klimat","ociepleni","emisj","co2","powódź","susz","temperatur"],"ind":["co2_pc","population","gdp","renewable"],"lb":"KLIMAT","ic":"🌍"},
    "health":{"kw":["pandem","epidem","wirus","zdrow","chorob","szpital","covid"],"ind":["health_spend","life_exp","population","gdp_pc"],"lb":"ZDROWIE","ic":"🏥"},
    "political":{"kw":["wybor","demokracj","autoryta","protest","rewolucj","korupcj","rząd","polity","destabiliz"],"ind":["gdp_pc","unemployment","population"],"lb":"POLITYCZNE","ic":"🗳️"},
    "energy":{"kw":["energ","gaz","ropa","lng","odnawialne","pipeline","rurociąg","elektrown","opec","zależnoś energ","paliw","węgiel"],"ind":["renewable","gdp","co2_pc"],"lb":"ENERGIA","ic":"⚡"},
    "migration":{"kw":["migracj","uchodźc","azyl","imigracja","przesiedl","demograf"],"ind":["migration","population","gdp_pc","unemployment"],"lb":"MIGRACJE","ic":"👥"},
    "nuclear":{"kw":["nuklear","atom","jądrow","broń masow","proliferacj","uran","głowic"],"ind":["mil_usd","mil_pct","gdp"],"lb":"NUKLEARNE","ic":"☢️"},
    "terrorism":{"kw":["terror","zamach","bomb","radykal","ekstrem","isis"],"ind":["population","gdp_pc","unemployment"],"lb":"TERRORYZM","ic":"💣"},
    "disinfo":{"kw":["dezinformacj","propagand","fake news","manipulacj","trolle","narracja"],"ind":["population","internet","gdp_pc"],"lb":"DEZINFORMACJA","ic":"📡"},
    "supply":{"kw":["łańcuch dostaw","supply chain","logistyk","port","surowc","blokad"],"ind":["exports","imports","gdp","fdi"],"lb":"SUPPLY CHAIN","ic":"📦"},
}

ENTITIES = {"polsk":"PL","poland":"PL","usa":"US","stanów":"US","ameryk":"US","niemiec":"DE","chin":"CN","rosj":"RU","ukrain":"UA","izrael":"IL","iran":"IR","arab":"SA","brytan":"GB","franc":"FR","japon":"JP","indi":"IN","brazyl":"BR","turc":"TR","kore":"KR","eston":"EE","łotw":"LV","litw":"LT","włoch":"IT","hiszp":"ES","kanad":"CA","austral":"AU","egipt":"EG","szwecj":"SE","finlandi":"FI","norweg":"NO","holand":"NL","gre":"GR","rumuni":"RO","węgi":"HU","czech":"CZ","palesty":"PS","irak":"IQ","syri":"SY","jemen":"YE","pakistan":"PK","afgani":"AF","algier":"DZ","maroko":"MA"}
GROUPS = {"bałtyc":["EE","LV","LT"],"nato":["US","GB","FR","DE","PL","TR","IT","ES","NL","NO","DK","CZ","RO","EE","LV","LT","SE","FI","CA","GR","HU"],"europ":["DE","FR","IT","ES","NL","PL","SE","NO","DK","FI","GR","RO","CZ","HU"],"brics":["BR","RU","IN","CN","ZA"],"g7":["US","GB","FR","DE","IT","CA","JP"],"bliski":["IL","IR","SA","IQ","SY","EG","TR"]}
NAMES = {"PL":"Polska","US":"USA","DE":"Niemcy","CN":"Chiny","RU":"Rosja","UA":"Ukraina","IL":"Izrael","IR":"Iran","SA":"A. Saudyjska","GB":"Wlk. Bryt.","FR":"Francja","JP":"Japonia","IN":"Indie","BR":"Brazylia","TR":"Turcja","KR":"Korea Płd.","EE":"Estonia","LV":"Łotwa","LT":"Litwa","IT":"Włochy","ES":"Hiszpania","CA":"Kanada","AU":"Australia","EG":"Egipt","SE":"Szwecja","FI":"Finlandia","NO":"Norwegia","NL":"Holandia","GR":"Grecja","RO":"Rumunia","HU":"Węgry","CZ":"Czechy","PS":"Palestyna","IQ":"Irak","SY":"Syria","YE":"Jemen","PK":"Pakistan","AF":"Afganistan","DZ":"Algieria","MA":"Maroko"}

def classify(text):
    lo = text.lower()
    sc = {t: sum(1 for k in v["kw"] if k in lo) for t, v in THREATS.items()}
    r = [t for t, s in sorted(sc.items(), key=lambda x: -x[1]) if s > 0][:3]
    return r or ["economic","political"]

def detect(text):
    lo = text.lower()
    cs = []
    for k, v in GROUPS.items():
        if k in lo: cs.extend(v)
    for k, v in ENTITIES.items():
        if k in lo: cs.append(v)
    return list(dict.fromkeys(cs))[:12] or ["US","CN","RU","DE","PL"]

# --- ENDPOINTS ---
@app.get("/api/health")
async def health():
    return {"status":"ok","version":"0.5","cache":len(CACHE)}

@app.post("/api/analyze")
async def analyze(request: Request):
    body = await request.json()
    claim = body.get("claim","").strip()
    if not claim: raise HTTPException(400, "Brak twierdzenia")

    threats = classify(claim)
    countries = detect(claim)
    inds = list(dict.fromkeys(i for t in threats for i in THREATS[t]["ind"]))[:5]

    data_table, log_entries = [], []
    ok_count, fail_count = 0, 0

    for ind in inds:
        for c in countries:
            try:
                series = await wb_fetch(c, ind)
                if series:
                    latest = series[-1]
                    change = None
                    if len(series) > 1 and series[0]["value"] and abs(series[0]["value"]) > 0:
                        change = {"pct": round((latest["value"]-series[0]["value"])/abs(series[0]["value"])*100, 1), "from_year": series[0]["year"]}
                    data_table.append({"country":c,"country_name":NAMES.get(c,c),"indicator":ind,"indicator_name":IND_NAMES.get(ind,ind),"value":latest["value"],"year":latest["year"],"change":change,"source":"World Bank"})
                    log_entries.append({"country":c,"country_name":NAMES.get(c,c),"indicator":ind,"indicator_name":IND_NAMES.get(ind,ind),"latest_value":latest["value"],"latest_year":latest["year"],"status":"ok"})
                    ok_count += 1
                else:
                    log_entries.append({"country":c,"indicator":ind,"status":"no_data"})
                    fail_count += 1
            except Exception as e:
                log_entries.append({"country":c,"indicator":ind,"status":"error","error":str(e)})
                fail_count += 1

    # Claude AI analysis
    ai = None
    key = os.environ.get("ANTHROPIC_API_KEY")
    if key:
        try:
            ctx = f"ZAGROŻENIA: {', '.join(THREATS[t]['lb'] for t in threats)}\nPODMIOTY: {', '.join(NAMES.get(c,c) for c in countries)}\n\n"
            for r in data_table:
                ctx += f"{r['country_name']}: {r['indicator_name']} = {r['value']:.2f} ({r['year']})"
                if r["change"]: ctx += f" [Δ: {'+' if r['change']['pct']>0 else ''}{r['change']['pct']}% od {r['change']['from_year']}]"
                ctx += "\n"
            async with httpx.AsyncClient(timeout=30) as cl:
                resp = await cl.post("https://api.anthropic.com/v1/messages",
                    headers={"x-api-key":key,"anthropic-version":"2023-06-01","content-type":"application/json"},
                    json={"model":"claude-sonnet-4-20250514","max_tokens":1200,
                        "system":"Jesteś analitykiem GOTHAM Intelligence. Weryfikujesz twierdzenia WYŁĄCZNIE danymi.\nZASADY: ZERO opinii politycznych. Pokaż obie strony. Nie mów kto jest agresorem — pokaż liczby. Wskaż brakujące dane.\nOdpowiedz TYLKO jako JSON (bez markdown):\n{\"verdict\":\"true|false|partial|nodata\",\"threat_level\":\"LOW|MEDIUM|HIGH|CRITICAL\",\"summary\":\"2-3 zdania po polsku\",\"supporting\":\"dane wspierające (2-3 zdania)\",\"contradicting\":\"dane podważające (2-3 zdania)\",\"missing\":\"czego brakuje (2-3 zdania)\",\"implications\":\"implikacje bezpieczeństwa (2-3 zdania)\",\"confidence\":0-100}",
                        "messages":[{"role":"user","content":f"\"{claim}\"\n\nDANE LIVE Z WORLD BANK API:\n{ctx}"}]})
            if resp.status_code == 200:
                txt = resp.json()["content"][0]["text"].replace("```json","").replace("```","").strip()
                try: ai = json.loads(txt)
                except:
                    m = __import__("re").search(r'\{[\s\S]*\}', txt)
                    if m: ai = json.loads(m.group())
        except Exception as e:
            ai = {"error": str(e)}

    return {
        "claim": claim,
        "threats": [{"type":t,"label":THREATS[t]["lb"],"icon":THREATS[t]["ic"]} for t in threats],
        "countries": [{"code":c,"name":NAMES.get(c,c)} for c in countries],
        "data": data_table,
        "fetch_log": log_entries,
        "stats": {"ok":ok_count,"fail":fail_count,"indicators":len(inds),"countries":len(countries)},
        "ai": ai,
        "meta": {"timestamp":datetime.now().isoformat(),"source":"World Bank API (live)","cached_entries":len(CACHE)},
    }

@app.get("/api/worldbank/{country}/{indicator}")
async def get_wb(country: str, indicator: str):
    data = await wb_fetch(country, indicator)
    return {"source":"worldbank","country":country,"indicator":indicator,"data":data}
