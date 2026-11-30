#!/usr/bin/env python3
"""Free, read-only heuristic GA4/GTM source and export auditor."""
import argparse,csv,json,re
from collections import defaultdict
from pathlib import Path
EXTS={".html",".htm",".js",".jsx",".ts",".tsx",".vue",".svelte",".php",".md",".json"}
SKIP={".git","node_modules","dist","build",".next","coverage","vendor"}
SIGNALS={"GTM ID":r"\bGTM-[A-Z0-9]+\b","GA4 ID":r"\bG-[A-Z0-9]{6,}\b","gtag":r"\bgtag\s*\(","GTM loader":r"googletagmanager\.com/gtm\.js","consent":r"gtag\s*\(\s*['\"]consent['\"]|consentMode|consent mode","dataLayer":r"\bdataLayer\b","SPA router":r"react-router|next/router|next/navigation|vue-router|BrowserRouter"}
def source_files(root):
 for p in root.rglob("*"):
  if p.is_file() and p.suffix.lower() in EXTS and not any(x in SKIP for x in p.parts):
   try:
    if p.stat().st_size<1500000:yield p
   except OSError:pass
def read_plan(path):
 if not path:return []
 if path.suffix.lower()==".csv":
  with path.open(encoding="utf-8-sig",newline="") as f:return list(csv.DictReader(f))
 d=json.loads(path.read_text(encoding="utf-8"));return d if isinstance(d,list) else d.get("events",[])
def split_params(s):return [x.strip() for x in (s or "").split(";") if x.strip()]
def object_keys(s):
 top,nested=set(),set();depth=0;quote=None;esc=False;i=0
 while i<len(s):
  c=s[i]
  if quote:
   if esc:esc=False
   elif c=="\\":esc=True
   elif c==quote:quote=None
   i+=1;continue
  if c in ("'","\""):
   j=i+1;e=False
   while j<len(s):
    if e:e=False
    elif s[j]=="\\":e=True
    elif s[j]==c:break
    j+=1
   if j<len(s) and re.match(r"\s*:",s[j+1:]):(top if depth==0 else nested).add(s[i+1:j])
   quote=c
  elif c in "{[":depth+=1
  elif c in "}]":depth=max(0,depth-1)
  elif c.isalpha() or c=="_":
   if i==0 or not(s[i-1].isalnum() or s[i-1]=="_"):
    m=re.match(r"[A-Za-z_$][\w$]*\s*:",s[i:])
    if m:(top if depth==0 else nested).add(m.group(0).split(":")[0].strip())
  i+=1
 return top,nested
def extract_hits(filename,src):
 hits=defaultdict(list)
 pat=re.compile(r"""trackEvent\s*\(\s*['"]([A-Za-z0-9_]+)['"]\s*,?\s*\{""")
 for m in pat.finditer(src):
  i=m.end();d=1;q=None;e=False
  while i<len(src) and d:
   c=src[i]
   if q:
    if e:e=False
    elif c=="\\":e=True
    elif c==q:q=None
   elif c in ("'","\""):q=c
   elif c=="{":d+=1
   elif c=="}":d-=1
   i+=1
  payload=src[m.end():i-1] if d==0 else ""
  top,nested=object_keys(payload)
  hits[m.group(1)].append({"file":filename,"top":top,"nested":nested})
 for m in re.finditer(r"""event\s*:\s*['"]([A-Za-z0-9_]+)['"]""",src):
  hits[m.group(1)].append({"file":filename,"top":set(),"nested":set()})
 for m in re.finditer(r"""gtag\s*\(\s*['"]event['"]\s*,\s*['"]([A-Za-z0-9_]+)['"]""",src):
  hits[m.group(1)].append({"file":filename,"top":set(),"nested":set()})
 return hits
def inspect_gtm(path):
 d=json.loads(path.read_text(encoding="utf-8"));cv=d.get("containerVersion",d)
 tags=cv.get("tag",[]) or [];trigs=cv.get("trigger",[]) or [];vars_=cv.get("variable",[]) or []
 inv=[];event_tags=[]
 for t in tags:
  inv.append((t.get("name","(unnamed)"),t.get("type","unknown"),", ".join(t.get("firingTriggerId",[])) or "None listed"))
  for p in t.get("parameter",[]) or []:
   if p.get("key") in ("eventName","event_name") and p.get("value"):event_tags.append((str(p["value"]),t.get("name","(unnamed)")))
 return {"tags":tags,"triggers":trigs,"variables":vars_,"inventory":inv,"event_tags":event_tags}
def audit(root,plan_path=None,gtm_path=None):
 texts={};signals=defaultdict(list);events=defaultdict(list)
 for p in source_files(root):
  try:s=p.read_text(encoding="utf-8",errors="ignore")
  except OSError:continue
  name=str(p.relative_to(root));texts[name]=s
  for label,pat in SIGNALS.items():
   n=len(re.findall(pat,s,re.I))
   if n:signals[label].append((name,n))
  for ev,hs in extract_hits(name,s).items():events[ev].extend(hs)
 plan=read_plan(plan_path) if plan_path else [];names={str(r.get("event_name","")).strip() for r in plan if r.get("event_name")}
 findings=[];html={k:v for k,v in texts.items() if Path(k).suffix.lower() in (".html",".htm")}
 ids=sorted({x for s in texts.values() for x in re.findall(r"\bGTM-[A-Z0-9]+\b",s)})
 if not ids:findings.append(("P1","No GTM ID detected in scanned source."))
 elif len(ids)>1:findings.append(("P1","Multiple distinct GTM IDs detected: "+", ".join(ids)))
 else:findings.append(("INFO","GTM ID detected: "+ids[0]+". This does not prove publication or firing."))
 if html:
  missing=[k for k,v in html.items() if not re.search(r"\bGTM-[A-Z0-9]+\b",v)]
  if missing:findings.append(("P1","HTML pages without GTM ID: "+", ".join(sorted(missing))))
  else:findings.append(("INFO",f"GTM ID reference found in all {len(html)} scanned HTML pages."))
 if signals["gtag"] and signals["GTM loader"]:findings.append(("P1","Both direct gtag() and GTM loader detected; check duplicate collection."))
 if not signals["consent"]:findings.append(("REVIEW","No obvious consent-mode signal in source; it may be configured in GTM or a CMP."))
 if signals["SPA router"]:findings.append(("REVIEW","SPA router detected; verify page_view on client-side navigation."))
 for row in plan:
  ev=str(row.get("event_name","")).strip()
  if not ev:continue
  hs=events.get(ev,[])
  if not hs:findings.append(("P1",f"Planned event '{ev}' has no statically detected implementation."));continue
  expected=split_params(row.get("key_parameters",""));top=set().union(*(h["top"] for h in hs));nested=set().union(*(h["nested"] for h in hs))
  missing=[];nested_only=[]
  for key in expected:
   leaf=key.rsplit(".",1)[-1] if "." in key else key
   if key in top:continue
   if key.startswith("items[].") and leaf in nested:continue
   if leaf in nested:nested_only.append(key)
   else:missing.append(key)
  if missing:findings.append(("P1",f"Event '{ev}' missing planned parameter key(s): {', '.join(missing)}."))
  if nested_only:findings.append(("P2",f"Event '{ev}' parameter(s) only occur in nested objects/arrays: {', '.join(nested_only)}. Confirm intended schema."))
 if plan:
  for ev in sorted(set(events)-names):findings.append(("P2",f"Implemented event '{ev}' is absent from the event plan."))
 joined="\n".join(texts.values())
 if "newsletter_signup" in joined and "preventDefault" in joined and not re.search(r"fetch\s*\(|XMLHttpRequest|\.submit\s*\(",joined):findings.append(("P1","Newsletter event may represent only a local form interaction; no obvious submission integration detected."))
 if re.search(r"demoCart\s*=\s*\[",joined):findings.append(("P1","Cart code assigns a new one-item array; verify whether repeated adds should accumulate."))
 if re.search(r"""['"]purchase['"]""",joined) and re.search(r"DEMO-|demo purchase|simulated",joined,re.I):findings.append(("INFO","Purchase event appears simulated/demo-only, not a verified transaction."))
 gtm=inspect_gtm(gtm_path) if gtm_path else None
 if gtm:
  if not gtm["tags"]:findings.append(("REVIEW","GTM export has no tags in parsed containerVersion."))
  if not gtm["triggers"]:findings.append(("REVIEW","GTM export has no triggers in parsed containerVersion."))
  if not any(t.get("type") in ("gaawe","googtag") for t in gtm["tags"]):findings.append(("REVIEW","No standard GA4 Event / Google tag type detected; inspect custom templates manually."))
 return {"texts":texts,"signals":signals,"events":events,"plan":plan,"findings":findings,"gtm":gtm}
def render(r,root,out):
 L=["# GA4 / GTM Analytics Audit","",f"- Project: {root}",f"- Text files scanned: {len(r['texts'])}","- Method: static source and optional GTM export inspection; no network calls.","","## Executive summary","Static findings require manual validation. This report does not prove GA4 receipt or GTM publication.","","## Detected signals","","| Signal | Files | Matches |","|---|---:|---:|"]
 for k,v in sorted(r["signals"].items()):L.append(f"| {k} | {len(v)} | {sum(n for _,n in v)} |")
 L+=["","## Findings",""]
 for sev,msg in r["findings"]:L.append(f"- **{sev}:** {msg}")
 L+=["","## Event inventory","","| Event | Evidence files |","|---|---|"]
 for ev,hs in sorted(r["events"].items()):L.append(f"| {ev} | {', '.join(sorted({h['file'] for h in hs}))} |")
 if not r["events"]:L.append("| — | No supported event patterns detected |")
 if r["plan"]:
  L+=["","## Event plan parameter review","","Parameter keys are checked statically; runtime values are not validated. Nested ecommerce item keys are distinguished from top-level keys.","","| Event | Planned parameters |","|---|---|"]
  for row in r["plan"]:L.append(f"| {row.get('event_name','')} | {', '.join(split_params(row.get('key_parameters',''))) or '—'} |")
 g=r["gtm"]
 if g:
  L+=["","## GTM export inspection","",f"- Tags: {len(g['tags'])}",f"- Triggers: {len(g['triggers'])}",f"- Variables: {len(g['variables'])}","","| Tag | Type | Firing trigger IDs |","|---|---|---|"]
  for n,t,tr in g["inventory"]:L.append(f"| {n} | {t} | {tr} |")
  if g["event_tags"]:
   L+=["","### Event names in tag parameters",""]
   for ev,n in g["event_tags"]:L.append(f"- {ev} — {n}")
 L+=["","## Limitations","","- Static scanning can miss dynamic events and GTM-only configuration.","- A dataLayer push is not proof of GA4 collection.","- A GTM ID is not proof the container is published or correctly configured.","- GTM export parsing is best-effort; custom templates require manual review.","- No legal/privacy compliance determination is made.",""]
 out.write_text("\n".join(L),encoding="utf-8")
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("--root",default=".");p.add_argument("--event-plan");p.add_argument("--gtm-export");p.add_argument("--out",default="analytics-audit-report.md");a=p.parse_args()
 root=Path(a.root).resolve()
 if not root.is_dir():p.error(f"not a directory: {root}")
 plan=Path(a.event_plan) if a.event_plan else None;gtm=Path(a.gtm_export) if a.gtm_export else None
 for label,path in (("event plan",plan),("GTM export",gtm)):
  if path and not path.is_file():p.error(f"{label} file not found: {path}")
 r=audit(root,plan,gtm);out=Path(a.out);render(r,root,out);print(f"Scanned {len(r['texts'])} files; {len(r['findings'])} finding(s). Report: {out.resolve()}")
if __name__=="__main__":main()
