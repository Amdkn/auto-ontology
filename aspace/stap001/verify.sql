-- Run only on isolated acceptance DB, as migration owner. No persistent fixtures.
BEGIN;
INSERT INTO aspace_v6.asset VALUES ('fixture:one','fixture','test','one','native_id','repo');
INSERT INTO aspace_v6.observation VALUES ('fixture:obs','fixture:one',now(),'synthetic',NULL,'fixture',repeat('a',64));
INSERT INTO aspace_semantic.approved_entity VALUES ('fixture:public','asset','synthetic','repo','fixture','fixture:approval');
SET LOCAL ROLE aspace_v6_reader;
DO $test$ BEGIN
 IF (SELECT count(*) FROM aspace_semantic.approved_entity WHERE id='fixture:public')<>1 THEN RAISE EXCEPTION 'read failed'; END IF;
 BEGIN
  PERFORM * FROM aspace_v6.asset; RAISE EXCEPTION 'private read allowed';
 EXCEPTION WHEN insufficient_privilege THEN NULL; END;
 BEGIN
  INSERT INTO aspace_semantic.approved_entity VALUES ('fixture:bad','asset','bad','repo','fixture','fixture'); RAISE EXCEPTION 'write allowed';
 EXCEPTION WHEN insufficient_privilege THEN NULL; END;
END $test$;
RESET ROLE;
SET LOCAL ROLE aspace_v6_writer;
DO $test$ BEGIN
 INSERT INTO aspace_v6.asset VALUES ('fixture:two','fixture','test','two','native_id','repo');
 INSERT INTO aspace_v6.asset VALUES ('fixture:two','fixture','test','two','native_id','repo') ON CONFLICT DO NOTHING;
 IF (SELECT count(*) FROM aspace_v6.asset WHERE id='fixture:two')<>1 THEN RAISE EXCEPTION 'idempotence failed'; END IF;
 BEGIN
  UPDATE aspace_v6.asset SET kind='bad' WHERE id='fixture:two'; RAISE EXCEPTION 'update allowed';
 EXCEPTION WHEN insufficient_privilege THEN NULL; END;
 BEGIN
  INSERT INTO aspace_v6.stap_passport VALUES ('fixture:two',3,3,'https://example.invalid',NULL,NULL,'EXTRACT');
  RAISE EXCEPTION 'unverified promotion allowed';
 EXCEPTION WHEN check_violation THEN NULL; END;
 BEGIN
  INSERT INTO aspace_v6.graph_node VALUES ('fixture:bad','evidence','fixture:two','receipt','bad','verified','fixture',NULL);
  RAISE EXCEPTION 'evidenceless verification allowed';
 EXCEPTION WHEN check_violation OR insufficient_privilege THEN NULL; END;
 BEGIN
  INSERT INTO aspace_semantic.approved_entity VALUES ('fixture:bad','asset','bad','repo','fixture','fixture'); RAISE EXCEPTION 'writer can self-approve projection';
 EXCEPTION WHEN insufficient_privilege THEN NULL; END;
END $test$;
DO $self_certification$ BEGIN
 BEGIN
  INSERT INTO aspace_v6.graph_node VALUES ('fixture:self','evidence','fixture:two','receipt','self','verified','fixture','fake-reference');
  RAISE EXCEPTION 'collector can self-certify';
 EXCEPTION WHEN insufficient_privilege THEN NULL; END;
 BEGIN
  INSERT INTO aspace_v6.coverage VALUES ('fixture:coverage','fixture','complete','none','fake-reference',now());
  RAISE EXCEPTION 'collector can self-certify coverage';
 EXCEPTION WHEN insufficient_privilege THEN NULL; END;
END $self_certification$;
RESET ROLE;
ROLLBACK;
SELECT 'STAP-001 SQL boundary probes passed' AS result;
