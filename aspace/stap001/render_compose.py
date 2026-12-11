"""Render the pinned stack with external database only. Refuse unexpected topology."""
import argparse
from pathlib import Path
import yaml
EXPECTED={"postgres","pgadmin","auto-ontology","ingestion-service","auto-ontology-migrate","frontend-migrate","auto-ontology-frontend"}
def render(data):
    services=data["services"]
    if set(services)!=EXPECTED: raise ValueError("upstream topology changed; review before deployment")
    for name in ("postgres","pgadmin"): del services[name]
    for name,s in services.items():
        env=s.setdefault("environment",{})
        if not isinstance(env,dict): raise ValueError("unexpected environment syntax")
        env["POSTGRES_HOST"]="${POSTGRES_HOST:?cloud host required}"
        env["POSTGRES_PORT"]="${POSTGRES_PORT:?cloud port required}"
        env["PGSSLMODE"]="verify-full"
        deps=s.get("depends_on",{})
        if isinstance(deps,list): s["depends_on"]=[x for x in deps if x not in ("postgres","pgadmin")]
        elif isinstance(deps,dict):
            for x in ("postgres","pgadmin"): deps.pop(x,None)
        else: raise ValueError("unexpected dependencies")
        if name in ("auto-ontology","auto-ontology-frontend","ingestion-service"):
            s["ports"]=["127.0.0.1:"+x for x in s.get("ports",[])]
    for name in ("postgres_data","pgadmin_data"): data.get("volumes",{}).pop(name,None)
    if not data.get("volumes"): data.pop("volumes",None)
    return data
def main():
    p=argparse.ArgumentParser(); p.add_argument("source",type=Path); p.add_argument("output",type=Path); a=p.parse_args()
    # Output at repository root: upstream Dockerfile contexts are relative.
    if a.output.resolve().parent!=a.source.resolve().parent: raise ValueError("output must be beside upstream compose")
    if a.output.exists(): raise FileExistsError(a.output)
    data=render(yaml.safe_load(a.source.read_text()))
    with a.output.open("x") as f: yaml.safe_dump(data,f,sort_keys=False)
if __name__=="__main__": main()
