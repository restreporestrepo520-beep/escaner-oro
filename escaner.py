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
    k = 2/(n+1); out = [vals[0]]
    for v in vals[1:]: out.append(v*k + out[-1]*(1-k))
    return out

def rsi(vals, n=14):
    gains, losses = [], []
    for i in range(1, len(vals)):
        d = vals[i]-vals[i-1]
        gains.append(max(d,0)); losses.append(max(-d,0))
    out = [50.0]*len(vals)
    ag, al = sum(gains[:n])/n, sum(losses[:n])/n
    for i in range(n, len(vals)):
        ag = (ag*(n-1)+gains[i-1])/n
        al = (al*(n-1)+losses[i-1])/n
        out[i] = 100 if al == 0 else 100 - 100/(1+ag/al)
    return out

url = "https://api.twelvedata.com/time_series?" + urllib.parse.urlencode({
    "symbol": "XAU/USD", "interval": "5min", "outputsize": 120,
    "apikey": TD_KEY, "format": "JSON"})
data = get(url)
if "values" not in data:
    print("Error TwelveData:", data); raise SystemExit

velas = list(reversed(data["values"]))
# La ultima vela puede estar formandose, usamos la anterior ya cerrada
velas = velas[:-1]
c = [float(v["close"]) for v in velas]
h = [float(v["high"]) for v in velas]
l = [float(v["low"]) for v in velas]
o = [float(v["open"]) for v in velas]

e9, e21, e50 = ema(c,9), ema(c,21), ema(c,50)
r = rsi(c)
macd = [a-b for a,b in zip(ema(c,12), ema(c,26))]
signal = ema(macd,9)
precio = c[-1]

# ATR 14
trs = [max(h[i]-l[i], abs(h[i]-c[i-1]), abs(l[i]-c[i-1])) for i in range(1,len(c))]
atr = sum(trs[-14:])/14

soporte = min(l[-30:-1]); resistencia = max(h[-30:-1])

alcista, bajista = [], []
if e9[-1] > e21[-1]: alcista.append("EMA9 sobre EMA21")
else: bajista.append("EMA9 bajo EMA21")
if precio > e50[-1]: alcista.append("Precio sobre EMA50")
else: bajista.append("Precio bajo EMA50")
if macd[-1] > signal[-1]: alcista.append("MACD alcista")
else: bajista.append("MACD bajista")
if 50 < r[-1] < 70: alcista.append(f"RSI {r[-1]:.0f} con fuerza")
if 30 < r[-1] < 50: bajista.append(f"RSI {r[-1]:.0f} debil")
if r[-1] <= 30: alcista.append(f"RSI {r[-1]:.0f} sobreventa")
if r[-1] >= 70: bajista.append(f"RSI {r[-1]:.0f} sobrecompra")
# Vela envolvente
if c[-1] > o[-1] and c[-2] < o[-2] and c[-1] > o[-2] and o[-1] < c[-2]:
    alcista.append("Envolvente alcista")
if c[-1] < o[-1] and c[-2] > o[-2] and c[-1] < o[-2] and o[-1] > c[-2]:
    bajista.append("Envolvente bajista")
# Pin bar
rango = h[-1]-l[-1]
if rango > 0 and (min(o[-1],c[-1])-l[-1]) > rango*0.6:
    alcista.append("Pin bar alcista")
if rango > 0 and (h[-1]-max(o[-1],c[-1])) > rango*0.6:
    bajista.append("Pin bar bajista")
if precio > resistencia: alcista.append("Rompio resistencia")
if precio < soporte: bajista.append("Rompio soporte")

# Solo alertar si algo acaba de pasar en esta vela, pa no repetir
cruce_alcista = e9[-2] <= e21[-2] and e9[-1] > e21[-1]
cruce_bajista = e9[-2] >= e21[-2] and e9[-1] < e21[-1]
macd_alcista = macd[-2] <= signal[-2] and macd[-1] > signal[-1]
macd_bajista = macd[-2] >= signal[-2] and macd[-1] < signal[-1]
vela_fuerte = any("Envolvente" in x or "Pin bar" in x or "Rompio" in x for x in alcista+bajista)

print(f"Precio {precio} RSI {r[-1]:.1f} Alcista {len(alcista)} Bajista {len(baj
