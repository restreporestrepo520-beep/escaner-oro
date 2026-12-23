import os, json, urllib.request, urllib.parse

TD_KEY = os.environ["TWELVEDATA_KEY"]
TG_TOKEN = os.environ["TELEGRAM_TOKEN"]
TG_CHAT = os.environ["TELEGRAM_CHAT_ID"]

def get(url):
    with urllib.request.urlopen(url, timeout=30) as r:
        return json.loads(r.read())

def enviar(texto):
    data = urllib.parse.urlencode({"chat_id": TG_CHAT, "text": texto}).encode()
    urllib.request.urlopen(f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage", data=data, timeout=30)

def ema(vals, n):
    k = 2/(n+1)
    out = [vals[0]]
    for v in vals[1:]:
        out.append(v*k + out[-1]*(1-k))
    return out

def rsi(vals, n=14):
    gains, losses = [], []
    for i in range(1, len(vals)):
        d = vals[i]-vals[i-1]
        gains.append(max(d, 0))
        losses.append(max(-d, 0))
    if len(gains) < n:
        return 50.0
    ag = sum(gains[-n:])/n
    al = sum(losses[-n:])/n
    if al == 0:
        return 100.0
    return 100 - 100/(1 + ag/al)

url = "https://api.twelvedata.com/time_series?" + urllib.parse.urlencode({
    "symbol": "XAU/USD", "interval": "5min",
    "outputsize": 120, "apikey": TD_KEY})
data = get(url)
vals = list(reversed(data["values"]))
closes = [float(v["close"]) for v in vals]
opens = [float(v["open"]) for v in vals]
highs = [float(v["high"]) for v in vals]
lows = [float(v["low"]) for v in vals]
hora = vals[-1]["datetime"]
precio = closes[-1]

e9 = ema(closes, 9)[-1]
e21 = ema(closes, 21)[-1]
e50 = ema(closes, 50)[-1]
r = rsi(closes)
macd = ema(closes, 12)[-1] - ema(closes, 26)[-1]

alcista = opens[-2] > closes[-2] and closes[-1] > opens[-1] and closes[-1] >= opens[-2] and opens[-1] <= closes[-2]
bajista = opens[-2] < closes[-2] and closes[-1] < opens[-1] and closes[-1] <= opens[-2] and opens[-1] >= closes[-2]
rango = highs[-1] - lows[-1]
pin_alcista = rango > 0 and (min(opens[-1], closes[-1]) - lows[-1]) > rango*0.6
pin_bajista = rango > 0 and (highs[-1] - max(opens[-1], closes[-1])) > rango*0.6

senal = None
if e9 > e21 > e50 and macd > 0 and 50 < r < 70 and (alcista or pin_alcista):
    senal = "COMPRA"
if e9 < e21 < e50 and macd < 0 and 30 < r < 50 and (bajista or pin_bajista):
    senal = "VENTA"

print(hora, precio, round(e9,2), round(e21,2), round(r,1), senal)

estado = {}
if os.path.exists("estado.json"):
    estado = json.load(open("estado.json"))

if senal and estado.get("ultima") != hora + senal:
    enviar(f"ORO {senal}\nPrecio: {precio}\nEMA9: {e9:.2f} EMA21: {e21:.2f}\nRSI: {r:.1f}\nHora vela: {hora}")
    estado["ultima"] = hora + senal
    json.dump(estado, open("estado.json", "w"))
