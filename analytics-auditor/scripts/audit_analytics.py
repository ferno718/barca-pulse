#!/usr/bin/env python3
"""Static GA4/GTM audit helper. Heuristic, dependency-free, no network access."""
import argparse, csv, json, re
from pathlib import Path
from collections import defaultdict, Counter

EXTS={".html",".htm",".js",".jsx",".ts",".tsx",".vue",".svelte",".php",".md",".json",".yml",".yaml"}
SKIP={".git","node_modules","dist","build",".next","coverage","vendor"}
PATS={
 "gtm":r"\bGTM-[A-Z0-9]+\b","ga4":r"\bG-[A-Z0-9]{6,}\b",
 "gtag":r"\bgtag\s*\(","gtm_script":r"googletagmanager\.com/gtm\.js",
 "consent":r"gtag\s*\(\s*['\"]consent['\"]|consentMode|consent mode",
 "dataLayer":r"\bdataLayer\b","spa":r"react-router|next/router|next/navigation|vue-router|BrowserRouter",
}
def files(root):
 for p in root.rglob("*"):
  if p.is_file() and p.suffix.lower() in EXTS and not any(x in SKIP for x in p.parts) and p.stat().st_size<1500000:
   yield p
def read_plan(path):
 if not path:return []
 if path.suffix.lower()==".csv":
  with path.open(encoding="utf-8-sig",newline="") as f:return list(csv.DictReader(f))
 obj=json.loads(path.read_text(encoding="utf-8"))
 return obj if isinstance(obj,list) else obj.get("events",[])
def main():
 ap=argparse.ArgumentParser()
 ap.add_argument("--root",default=".");ap.add_argument("--event-plan");ap.add_argument("--gtm-export");ap.add_argument("--out",default="analytics-audit-report.md")
 a=ap.parse_args();root=Path(a.root).resolve()
 if not root.is_dir():raise SystemExit(f"Not a directory: {root}")
 texts={};signals=defaultdict(list);event_hits=defaultdict(list)
 for p in files(root):
  try:s=p.read_text(encoding="utf-8",errors="ignore")
  except OSError:continue
  rel=str(p.relative_to(root));texts[rel]=s
  for k,pat in PATS.items():
   n=len(re.findall(pat,s,re.I))
   if n:signals[k].append((rel,n))
  # project helper calls: trackEvent("event_name", {...})
  for m in re.finditer(r"""trackEvent\s*\(\s*['"]([a-zA-Z0-9_]+)['"]\s*(?:,\s*\{([^}]*)\})?""",s,re.S):
   event_hits[m.group(1)].append((rel,m.group(2) or ""))
  # direct dataLayer object literal event fields
  for m in re.finditer(r"""(?:event)\s*:\s*['"]([a-zA-Z0-9_]+)['"]""",s):
   event_hits[m.group(1)].append((rel,"direct dataLayer event"))
  for m in re.finditer(r"""gtag\s*\(\s*['"]event['"]\s*,\s*['"]([a-zA-Z0-9_]+)['"]""",s):
   event_hits[m.group(1)].append((rel,"gtag event"))
 plan=read_plan(Path(a.event_plan)) if a.event_plan else []
 plan_names={str(x.get("event_name","")).strip() for x in plan if x.get("event_name")}
 findings=[]
 html={k:v for k,v in texts.items() if Path(k).suffix.lower() in {".html",".htm"}}
 gtm_ids={x for s in texts.values() for x in re.findall(r"\bGTM-[A-Z0-9]+\b",s)}
 if gtm_ids:
  findings.append(("INFO",f"GTM container ID(s) found: {', '.join(sorted(gtm_ids))}. Verify the same container is intentional across environments."))
 else:findings.append(("WARN","No GTM container ID found in scanned text files."))
 if len(gtm_ids)>1:findings.append(("P1","Multiple distinct GTM IDs found; check environment configuration and accidental duplicate containers."))
 page_ids={k:set(re.findall(r"\bGTM-[A-Z0-9]+\b",v)) for k,v in html.items()}
 if html:
  missing=[k for k,v in page_ids.items() if not v]
  if missing:findings.append(("P1","HTML pages without a detected GTM ID: "+", ".join(missing)))
  else:findings.append(("INFO",f"GTM ID reference detected on all {len(html)} scanned HTML pages. This does not prove container publication or correct firing."))
 if signals["gtag"] and signals["gtm_script"]:findings.append(("P1","Both direct gtag() and GTM script references detected; verify events are not duplicated."))
 if not signals["consent"]:findings.append(("REVIEW","No obvious consent-mode signal detected. A CMP or GTM consent configuration may exist outside scanned files."))
 if signals["spa"]:findings.append(("REVIEW","SPA router signal detected; verify route-change page_view behaviour."))
 if plan:
  missing=sorted(plan_names-set(event_hits));extra=sorted(set(event_hits)-plan_names)
  if missing:findings.append(("P1","Planned events not statically detected: "+", ".join(missing)))
  if extra:findings.append(("P2","Detected events absent from plan: "+", ".join(extra)))
 # Source-specific semantic heuristics
 joined="\n".join(texts.values())
 if re.search(r"newsletter_signup",joined) and re.search(r"preventDefault",joined) and not re.search(r"fetch\s*\(|XMLHttpRequest|\.submit\s*\(",joined):
  findings.append(("P1","Newsletter event may represent only a local form interaction: no obvious submission/network integration detected. Do not report it as a confirmed subscription."))
 if re.search(r"demoCart\s*=\s*\[",joined):
  findings.append(("P1","Cart state appears to be replaced with a one-item array; verify whether repeated add-to-cart actions should accumulate items."))
 if re.search(r"['\"]purchase['\"]",joined) and re.search(r"DEMO-|demo purchase|simulated",joined,re.I):
  findings.append(("INFO","Purchase tracking appears to be a simulated/demo event, not a real transaction."))
 out=["# GA4 / GTM Analytics Audit","",f"- Project: `{root}`",f"- Text files scanned: {len(texts)}","- Method: static source scan; no network calls or private account access.","","## Executive summary","Static findings require manual confirmation. This report does not prove that GA4 receives events or that a GTM container is published.","","## Detected signals","| Signal | Files | Matches |","|---|---:|---:|"]
 for k,vals in sorted(signals.items()):out.append(f"| {k} | {len(vals)} | {sum(n for _,n in vals)} |")
 out+=["","## Findings",""]
 for sev,msg in findings:out.append(f"- **{sev}:** {msg}")
 out+=["","## Event inventory",""]
 if event_hits:
  out+=["| Event | Evidence files |","|---|---|"]
  for name,evs in sorted(event_hits.items()):out.append(f"| `{name}` | {', '.join(sorted({f for f,_ in evs}))} |")
 else:out.append("No supported event patterns detected; events may be abstracted or configured only in GTM.")
 if plan:
  out+=["","## Event plan comparison","", "| Planned event | Static evidence |", "|---|---|"]
  for name in sorted(plan_names):out.append(f"| `{name}` | {'Detected' if name in event_hits else 'Not detected — manual review required'} |")
  out+=["","Parameter review is heuristic. Inspect event payloads manually; matching event names alone does not validate parameter names, values, or nesting."]
 if a.gtm_export:
  try:
   obj=json.loads(Path(a.gtm_export).read_text(encoding="utf-8"));cv=obj.get("containerVersion",obj)
   out+=["",f"GTM export parsed: {len(cv.get('tag',[]))} tags, {len(cv.get('trigger',[]))} triggers."]
  except Exception as e:out+=["",f"GTM export could not be parsed: {e}"]
 out+=["","## Limitations","", "- Static scanning can miss dynamically generated events and GTM-only configuration.", "- A dataLayer push is not proof of GA4 collection.", "- A GTM ID is not proof that the container is published or correctly configured.", "- No legal/privacy compliance determination is made.",""]
 Path(a.out).write_text("\n".join(out),encoding="utf-8")
 print(f"Scanned {len(texts)} files; report: {Path(a.out).resolve()}")
if __name__=="__main__":main()
