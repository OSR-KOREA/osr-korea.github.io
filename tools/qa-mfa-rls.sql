-- Isolated PostgreSQL 17 RLS rehearsal. Runs only in disposable GitHub Actions DB.
-- This is NOT a production migration. Existing owner/editor policies must remain.
begin;
create schema auth;
create or replace function auth.jwt() returns jsonb language sql stable as $$
 select coalesce(nullif(current_setting('request.jwt.claims', true),''),'{}')::jsonb
$$;
create role osr_test_anon nologin;
create role osr_test_auth nologin;
grant usage on schema public,auth to osr_test_anon,osr_test_auth;
grant execute on function auth.jwt() to osr_test_anon,osr_test_auth;

create table public.osr_posts_fixture(
  id int primary key, status text not null, kind text not null, event_date date not null
);
insert into public.osr_posts_fixture(id,status,kind,event_date) values
 (1,'published','event','2026-11-01'),
 (2,'draft','event','2026-11-01'),
 (3,'published','notice','2099-01-01'),
 (4,'published','notice','2026-11-01');
create table public.osr_admins_fixture(id int primary key, role text not null);
insert into public.osr_admins_fixture values (1,'owner');
alter table public.osr_posts_fixture enable row level security;
alter table public.osr_admins_fixture enable row level security;
grant select on public.osr_posts_fixture to osr_test_anon;
grant select,insert,update,delete on public.osr_posts_fixture to osr_test_auth;
grant select on public.osr_admins_fixture to osr_test_auth;

-- Represent existing permissive policies. They are NOT removed or replaced.
create policy existing_anon_read on public.osr_posts_fixture for select to osr_test_anon
 using (status='published' and (kind<>'notice' or event_date<=current_date));
create policy existing_authenticated_read on public.osr_posts_fixture for select to osr_test_auth using (true);
create policy existing_authenticated_insert on public.osr_posts_fixture for insert to osr_test_auth with check (true);
create policy existing_authenticated_update on public.osr_posts_fixture for update to osr_test_auth using (true) with check (true);
create policy existing_authenticated_delete on public.osr_posts_fixture for delete to osr_test_auth using (true);
create policy existing_admin_read on public.osr_admins_fixture for select to osr_test_auth using (true);

-- Proposed extra restrictive MFA gates; never enable these on live OSR from CI.
create policy draft_and_public_aal2_read on public.osr_posts_fixture
 as restrictive for select to osr_test_auth
 using ((status='published' and (kind<>'notice' or event_date<=current_date))
   or (select auth.jwt()->>'aal')='aal2');
create policy posts_aal2_insert on public.osr_posts_fixture
 as restrictive for insert to osr_test_auth with check ((select auth.jwt()->>'aal')='aal2');
create policy posts_aal2_update on public.osr_posts_fixture
 as restrictive for update to osr_test_auth
 using ((select auth.jwt()->>'aal')='aal2') with check ((select auth.jwt()->>'aal')='aal2');
create policy posts_aal2_delete on public.osr_posts_fixture
 as restrictive for delete to osr_test_auth using ((select auth.jwt()->>'aal')='aal2');
create policy admins_aal2_read on public.osr_admins_fixture
 as restrictive for select to osr_test_auth using ((select auth.jwt()->>'aal')='aal2');

set role osr_test_anon;
set request.jwt.claims = '{"aal":"aal1"}';
do $$
declare n integer;
begin
 select count(*) into n from public.osr_posts_fixture;
 if n<>2 then raise exception 'anon public content changed, found %',n; end if;
 raise notice 'PASS anonymous published content unaffected';
end$$;
reset role;

set role osr_test_auth;
set request.jwt.claims = '{"aal":"aal1"}';
do $$
declare n integer; blocked boolean:=false;
begin
 select count(*) into n from public.osr_posts_fixture;
 if n<>2 then raise exception 'AAL1 published content blocked or draft leaked, found %',n; end if;
 select count(*) into n from public.osr_admins_fixture;
 if n<>0 then raise exception 'AAL1 privileged admin read leaked'; end if;
 begin
  insert into public.osr_posts_fixture values (5,'published','event','2026-11-01');
 exception when insufficient_privilege then blocked:=true;
 end;
 if not blocked then raise exception 'AAL1 post INSERT allowed'; end if;
 update public.osr_posts_fixture set status='archived' where id=1;
 get diagnostics n = row_count;
 if n<>0 then raise exception 'AAL1 UPDATE modified published content'; end if;
 delete from public.osr_posts_fixture where id=1;
 get diagnostics n = row_count;
 if n<>0 then raise exception 'AAL1 DELETE removed published content'; end if;
 raise notice 'PASS AAL1 published reads maintained; admin read and post insert/update/delete blocked';
end$$;
reset role;

set role osr_test_auth;
set request.jwt.claims = '{"aal":"aal2"}';
do $$
declare n integer;
begin
 select count(*) into n from public.osr_posts_fixture;
 if n<>4 then raise exception 'AAL2 cannot read drafts or future notices, found %',n; end if;
 select count(*) into n from public.osr_admins_fixture;
 if n<>1 then raise exception 'AAL2 admin read denied'; end if;
 insert into public.osr_posts_fixture values (6,'draft','event','2026-11-01');
 update public.osr_posts_fixture set status='published' where id=6;
 delete from public.osr_posts_fixture where id=6;
 raise notice 'PASS AAL2 owner/admin read and post insert/update/delete';
end$$;
reset role;

do $$
declare n integer;
begin
 select count(*) into n from pg_policies
 where schemaname='public' and tablename='osr_posts_fixture' and permissive='PERMISSIVE';
 if n<>5 then raise exception 'existing permissive policies changed, found %',n; end if;
 raise notice 'PASS original five permissive policies preserved';
end$$;
rollback;
