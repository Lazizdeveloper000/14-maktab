#!/usr/bin/env python3
"""
Ishlatish:  python fix_vaqt.py index.html
- Asl fayl index.backup.html nomi bilan saqlanadi
- Tuzatilgan natija index.html ga yoziladi
"""
import re, shutil, sys

path = sys.argv[1] if len(sys.argv) > 1 else "index.html"
src = open(path, encoding="utf-8").read()
shutil.copyfile(path, path.replace(".html", ".backup.html"))

NEW_SYNC = r"""/* ---------------- Aniq vaqt bilan sinxronlash ---------------- */
      const isoMs = (s, zone) => Date.parse(String(s).replace(/(\.\d{3})\d+/, "$1") + (zone || ""));
      const median = a => { a = a.slice().sort((x, y) => x - y); const m = a.length >> 1; return a.length % 2 ? a[m] : (a[m - 1] + a[m]) / 2; };

      async function fetchServerTime() {
        const get = (url, opt = {}) => {
          const c = new AbortController(), id = setTimeout(() => c.abort(), 5000);
          return fetch(url, { cache: "no-store", ...opt, signal: c.signal }).finally(() => clearTimeout(id));
        };
        const valid = ms => Number.isFinite(ms) && ms > 1.7e12;

        const apis = [
          ["worldtimeapi.org", async () => {
            const j = await (await get("https://worldtimeapi.org/api/timezone/Asia/Tashkent")).json();
            return isoMs(j.datetime);
          }],
          ["timeapi.io", async () => {
            const j = await (await get("https://timeapi.io/api/time/current/zone?timeZone=Asia%2FTashkent")).json();
            return isoMs(j.dateTime, "+05:00");
          }]
        ];
        const runApi = async ([src, fn]) => {
          const t0 = Date.now(); const ms = await fn(); const t1 = Date.now();
          if (!valid(ms)) throw 0;
          return { src, off: ms - (t0 + t1) / 2 };
        };
        const header = async () => {
          const t0 = Date.now();
          const r = await get(location.pathname + "?_=" + Date.now(), { method: "HEAD" });
          const t1 = Date.now();
          const h = r.headers.get("date"), age = +r.headers.get("age") || 0;
          if (!h || age > 0) throw 0;
          const ms = Date.parse(h) + 500;
          if (!valid(ms)) throw 0;
          return { src: "sayt serveri", off: ms - (t0 + t1) / 2 };
        };

        const res = await Promise.allSettled(apis.map(runApi));
        const ok = res.filter(r => r.status === "fulfilled").map(r => r.value);
        if (ok.length) return { src: ok.map(x => x.src).join(" + "), err: median(ok.map(x => x.off)) };
        if (/^https?:$/.test(location.protocol)) {
          try { const h = await header(); return { src: h.src, err: h.off }; } catch (e) {}
        }
        return null;
      }

      async function syncTime() {
        let r = null;
        try { r = await fetchServerTime(); } catch (e) {}
        if (r) { syncOff = r.err; syncInfo = r; }
        syncDone = true;
        paintSync(); lastSig = ""; lastLoop = 0;
        return !!r;
      }
      function paintSync() {
        const e = $("bsSync");
        if (demoOn) setText(e, "🧪 Demo vaqti (haqiqiy emas)");
        else if (syncInfo) setText(e, `✅ Aniq vaqt bilan sinxronlangan (${syncInfo.src})${Math.abs(syncInfo.err) > 3000 ? ` · qurilma soati ${Math.round(Math.abs(syncInfo.err) / 1000)} soniyaga xato edi — to'g'rilandi` : ""}`);
        else setText(e, "🕒 Qurilma soati ishlatilmoqda (Toshkent vaqti, UTC+5)");
      }

      """

steps = []

# 1) o'zgaruvchi e'loni
a = "let syncOff = 0, demoOff = 0, demoOn = false, syncInfo = null;"
if a in src:
    src = src.replace(a, "let syncOff = 0, demoOff = 0, demoOn = false, syncInfo = null, syncDone = false;")
    steps.append("1 ✔ syncDone qo'shildi")
else:
    steps.append("1 ✖ topilmadi (allaqachon tuzatilganmi?)")

# 2) sinxronlash bloki
m = re.search(r"/\* -+ Aniq vaqt bilan sinxronlash -+ \*/.*?(?=/\* -+ Demo -+ \*/)", src, re.S)
if m:
    src = src[:m.start()] + NEW_SYNC + src[m.end():]
    steps.append("2 ✔ sinxronlash funksiyalari almashtirildi")
else:
    steps.append("2 ✖ sinxronlash bloki topilmadi")

# 3) qo'ng'iroq tekshiruvi
b = "if (active && cfg.auto) checkEvents(T);"
if b in src:
    src = src.replace(b, "if (active && cfg.auto && syncDone) checkEvents(T);")
    steps.append("3 ✔ qo'ng'iroq sinxrondan keyin ishlaydi")
else:
    steps.append("3 ✖ topilmadi")

# 4) keraksiz startClock
m = re.search(r"\n\s*function startClock\(\) \{.*?document\.addEventListener\('DOMContentLoaded', startClock\);\s*", src, re.S)
if m:
    src = src[:m.start()] + "\n\n" + src[m.end():]
    steps.append("4 ✔ keraksiz startClock o'chirildi")
else:
    steps.append("4 ✖ startClock topilmadi")

open(path, "w", encoding="utf-8").write(src)
print("\n".join(steps))
print("Tayyor. Asl nusxa:", path.replace(".html", ".index.html"))