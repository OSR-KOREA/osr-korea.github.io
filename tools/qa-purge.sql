-- Run only against a disposable PostgreSQL database.
BEGIN;
CREATE SCHEMA osr_purge_fixture;
CREATE TABLE osr_purge_fixture.inquiries(id integer PRIMARY KEY,status text,closed_at timestamptz,legal_hold boolean NOT NULL);
CREATE TABLE osr_purge_fixture.outbox(id integer REFERENCES osr_purge_fixture.inquiries ON DELETE CASCADE);
CREATE TABLE osr_purge_fixture.history(id integer REFERENCES osr_purge_fixture.inquiries ON DELETE CASCADE);
CREATE TABLE osr_purge_fixture.purge_log(purged_count integer);
INSERT INTO osr_purge_fixture.inquiries VALUES
(1,'closed',now()-interval '91 days',false),(2,'answered',now()-interval '91 days',false),
(3,'closed',now()-interval '89 days',false),(4,'closed',now()-interval '90 days',false),
(5,'closed',now()-interval '91 days',true),(6,'working',now()-interval '91 days',false),(7,'closed',NULL,false);
INSERT INTO osr_purge_fixture.outbox SELECT id FROM osr_purge_fixture.inquiries;
INSERT INTO osr_purge_fixture.history SELECT id FROM osr_purge_fixture.inquiries;
CREATE FUNCTION osr_purge_fixture.purge() RETURNS integer LANGUAGE plpgsql SECURITY INVOKER SET search_path TO '' AS $$
DECLARE n integer;
BEGIN
 DELETE FROM osr_purge_fixture.inquiries WHERE status IN ('answered','closed') AND closed_at<now()-interval '90 days' AND NOT legal_hold;
 GET DIAGNOSTICS n=ROW_COUNT;
 INSERT INTO osr_purge_fixture.purge_log VALUES(n);
 RETURN n;
END $$;
DO $$
BEGIN
 IF osr_purge_fixture.purge()<>2 THEN RAISE EXCEPTION 'wrong purge count'; END IF;
 IF (SELECT array_agg(id ORDER BY id) FROM osr_purge_fixture.inquiries) IS DISTINCT FROM ARRAY[3,4,5,6,7] THEN RAISE EXCEPTION 'wrong retained inquiries'; END IF;
 IF (SELECT array_agg(id ORDER BY id) FROM osr_purge_fixture.outbox) IS DISTINCT FROM ARRAY[3,4,5,6,7] THEN RAISE EXCEPTION 'wrong outbox cascade'; END IF;
 IF (SELECT array_agg(id ORDER BY id) FROM osr_purge_fixture.history) IS DISTINCT FROM ARRAY[3,4,5,6,7] THEN RAISE EXCEPTION 'wrong history cascade'; END IF;
 IF osr_purge_fixture.purge()<>0 THEN RAISE EXCEPTION 'repeat purge failed'; END IF;
 IF (SELECT array_agg(purged_count ORDER BY purged_count) FROM osr_purge_fixture.purge_log) IS DISTINCT FROM ARRAY[0,2] THEN RAISE EXCEPTION 'wrong purge log'; END IF;
 RAISE NOTICE 'PASS purge conditions, cascade, logging and repeat execution';
END $$;
ROLLBACK;
