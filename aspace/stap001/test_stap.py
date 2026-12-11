import copy,json,unittest
from ingest import normalize
from render_compose import render, EXPECTED
class Tests(unittest.TestCase):
 def fixture(self):
  s={"kind":"aspace.resource-discovery.snapshot","date":"2026-12-11","github":{"owner_scope":"fixture","repositories":[{"name":"repo"}]},"vercel":{"team":"fixture","projects":[]},"supabase":{"projects":[]},"airtable":{"workspaces":[{"id":"one","name":"workspace","permission":"owner"}],"bases":[]},"notion":{"connected_scopes":[]},"clickup":{"hierarchies":[]},"drive":{"aspace_root":{"folders":[]}}}
  for v in s.values():
   if isinstance(v,dict): v["coverage"]="partial"
  return json.dumps(s).encode()
 def test_determinism(self): self.assertEqual(normalize(self.fixture()),normalize(self.fixture()))
 def test_assets(self): self.assertEqual(len(normalize(self.fixture())["asset"]),2)
 def test_observations(self): self.assertEqual(len(normalize(self.fixture())["observation"]),2)
 def test_provisional(self): self.assertEqual(normalize(self.fixture())["asset"][0][4],"name_locator_provisional")
 def test_coverage(self): self.assertNotIn("complete",[v[2] for v in normalize(self.fixture())["coverage"]])
 def test_evidence_not_certified(self): self.assertTrue(all(v[5]=="observed" for v in normalize(self.fixture())["graph_node"]))
 def test_reject_unknown(self):
  with self.assertRaises(ValueError): normalize(b'{"kind":"unknown"}')
 def compose(self):
  return {"services":{n:{"environment":{"POSTGRES_HOST":"postgres"},"depends_on":{"postgres":{"condition":"service_started"}}} for n in EXPECTED},"volumes":{"postgres_data":{},"pgadmin_data":{}}}
 def test_compose_no_database(self):
  d=render(self.compose()); self.assertNotIn("postgres",d["services"]); self.assertNotIn("pgadmin",d["services"]); self.assertNotIn("volumes",d)
  self.assertTrue(all("postgres" not in s["depends_on"] for s in d["services"].values()))
 def test_compose_cloud_host_required(self):
  d=render(self.compose()); self.assertTrue(all(":?" in s["environment"]["POSTGRES_HOST"] for s in d["services"].values()))
 def test_compose_drift(self):
  d=self.compose();d["services"]["other"]={}
  with self.assertRaises(ValueError):render(d)
if __name__=="__main__": unittest.main()
