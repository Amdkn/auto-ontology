"""Private snapshot importer. Dry-run by default; database writes are parameterized."""
import argparse, hashlib, json, os
from pathlib import Path

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()

def normalize(raw):
    s=json.loads(raw)
    if s["kind"] != "aspace.resource-discovery.snapshot": raise ValueError("unsupported snapshot")
    sha=hashlib.sha256(raw).hexdigest()
    ref="sha256:"+sha
    date=s["date"]
    assets=[]; observations=[]; coverage=[]; nodes=[]
    groups=[
      ("github",s["github"]["owner_scope"],"repository",s["github"]["repositories"]),
      ("vercel",s["vercel"]["team"],"project",s["vercel"]["projects"]),
      ("supabase","observed_organizations","project",s["supabase"]["projects"]),
      ("airtable","account","workspace",s["airtable"]["workspaces"]),
      ("airtable","account","base",s["airtable"]["bases"]),
      ("notion","connected_account","workspace",s["notion"]["connected_scopes"]),
      ("clickup","connected_account","workspace",[{"id":r["id"],"name":r["space"]} for r in s["clickup"]["hierarchies"]]),
      ("drive","aspace_root","folder",s["drive"]["aspace_root"]["folders"])]
    for provider,scope,kind,rows in groups:
        for r in rows:
            native=str(r.get("id") or r["name"])
            aid="asset:"+digest([provider,scope,native])
            assets.append((aid,provider,scope,native,"native_id" if r.get("id") else "name_locator_provisional",kind))
            observations.append(("obs:"+digest([aid,sha]),aid,date,r["name"],r.get("status"),ref,sha))
            if r.get("permission"):
                nodes.append(("node:"+digest([aid,sha,"permission"]),"authority",aid,"permission_observation",r["permission"],"observed",ref,None))
    for p in ("github","vercel","supabase","airtable","notion","clickup","drive","local_disks","cognitive_exports","model_endpoints","heartbeat_registries"):
        status="partial" if p in s else "not_scanned"
        coverage.append(("cov:"+digest([p,sha]),p,status,str(s[p]["coverage"]) if p in s else "not in input snapshot",ref,date))
    nodes.append(("node:"+digest([sha,"snapshot"]),"evidence",None,"snapshot_digest",sha,"observed",ref,None))
    return {"asset":assets,"observation":observations,"coverage":coverage,"graph_node":nodes}

SQL={
 "asset":"INSERT INTO aspace_v6.asset VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",
 "observation":"INSERT INTO aspace_v6.observation VALUES (%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",
 "coverage":"INSERT INTO aspace_v6.coverage VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",
 "graph_node":"INSERT INTO aspace_v6.graph_node VALUES (%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING"}
def load(rows,dsn):
    import psycopg
    with psycopg.connect(dsn,sslmode="verify-full") as db:
        with db.cursor() as cur:
            cur.execute("SELECT current_user, pg_has_role(current_user,'aspace_v6_writer','MEMBER'), pg_has_role(current_user,'aspace_v6_reader','MEMBER'), rolsuper, rolbypassrls, rolcreaterole, rolcreatedb FROM pg_roles WHERE rolname=current_user")
            user,writer,reader,superuser,bypass,createrole,createdb=cur.fetchone()
            if not writer or reader or superuser or bypass or createrole or createdb: raise PermissionError("dedicated writer required")
            for table, values in rows.items():
                if values: cur.executemany(SQL[table],values)
def main():
    p=argparse.ArgumentParser(); p.add_argument("snapshot",type=Path); p.add_argument("--apply",action="store_true"); a=p.parse_args()
    rows=normalize(a.snapshot.read_bytes())
    if a.apply: load(rows,os.environ["ASPACE_WRITER_DSN"])
    print(json.dumps({"applied":a.apply,"counts":{k:len(v) for k,v in rows.items()}},sort_keys=True))
if __name__=="__main__": main()
