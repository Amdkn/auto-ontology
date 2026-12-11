# STAP-001 — A'Space Sovereign Ontology / V6
Status: implementation branch, not certified L3. Base fork revision c4495670947eb7b4616f0dd9900e5ced2a48ca1e (upstream provenance must be independently reconciled).
Production persistence target: a dedicated Supabase PostgreSQL project; no local database service is required. No reuse of the Marketplace production DB. No new SaaS project is assumed provisioned.
The NVIDIA stack owns its existing catalog and frontend schemas; the A'Space authority plane is separate. Do not run vendor migrations against existing business databases. Preserve NVIDIA license/notices. 
## Deployment sequence
1. Confirm dedicated project and cost, obtain separate TLS-verified migration, runtime writer and semantic reader credentials via approved secret store. Apply 001_estate.sql as migration administrator to empty V6 project; run verify.sql on test database. Assign NOLOGIN group roles to dedicated login roles only after reviewing role memberships; never give model a privileged credential.
2. Use ingest.py to import the original private discovery snapshot with the writer DSN. No snapshots, passwords or private conversations belong in this public fork. Dry-run without DSN first. Observations are not certified claims; missing coverage is unknown. Import is idempotent by observation digest. No inferred dependencies.
3. Manually approve minimal public-safe semantic terms/rows for the semantic projection; the source connection is exclusively the semantic reader, not the owner. No auto-export of private corpus. Run actual negative permission probes.
4. Render the cloud compose file with render_compose.py from pinned upstream docker-compose.yml. The generated stack has no postgres/pgadmin. Configure upstream .env using .env.example plus cloud.env.example; no committed secrets, distinct source/catalog credentials. The upstream catalog still assumes public/frontend; verify Alembic/Prisma, TLS driver settings, pgvector schema resolution and auth on disposable dedicated project BEFORE production. Retain Better Auth until identity migration is proven. A'Space schemas are not the vendor catalog.
5. Verify independent model role contracts, run end-to-end catalog/MCP, export/reimport and gold SQL tests. Do not promote L3 until independent execution, contract integrity and S0 certification.
## Scope
Estate, Work, Knowledge, Capability, Authority and Evidence graphs share stable typed entities and relations; the authority plane supports append-only observations. Future action engine, event replay, cognitive archaeology, STAP assimilation factory, Madinat and NEO integration retain full scope; not represented as completed by this change. Local raw archive remains private; only approved derived records can leave the device.
## Tests
python -m unittest discover -s aspace/stap001 -p 'test_*.py'
psql "$MIGRATION_DSN" -v ON_ERROR_STOP=1 -f aspace/stap001/001_estate.sql
psql "$MIGRATION_DSN" -v ON_ERROR_STOP=1 -f aspace/stap001/verify.sql
Tests run on isolated PostgreSQL, not on a production database. CI is not a substitute for Supabase runtime verification.
