-- OSR contact-data MFA RLS rehearsal only. Do not deploy to the live project.
-- Reproduces owner/contact-staff authorization using fake UUIDs and ephemeral data.
begin;
create schema auth;
create schema osr_private;
create function auth.jwt() returns jsonb language sql stable as $$
 select coalesce(nullif(current_setting('request.jwt.claims',true),''),'{}')::jsonb
$$;
create function auth.uid() returns uuid language sql stable as $$
 select nullif(auth.jwt()->>'sub','')::uuid
$$;
create role osr_contact_anon nologin;
create role osr_contact_auth nologin;
grant usage on schema public,auth,osr_private to osr_contact_anon,osr_contact_auth;
grant execute on function auth.jwt(),auth.uid() to osr_contact_anon,osr_contact_auth;

create table public.osr_admins_fixture(user_id uuid primary key,role text not null);
create table public.osr_contact_staff_fixture(user_id uuid primary key);
create table public.osr_inquiries_fixture(id int primary key,status text not null);
create table public.osr_contact_history_fixture(id int primary key);
create table public.osr_contact_outbox_fixture(id int primary key);
insert into public.osr_admins_fixture values
 ('11111111-1111-4111-8111-111111111111','owner'),
 ('22222222-2222-4222-8222-222222222222','editor');
insert into public.osr_contact_staff_fixture values ('33333333-3333-4333-8333-333333333333');
insert into public.osr_inquiries_fixture values (1,'new');
insert into public.osr_contact_history_fixture values (1);
insert into public.osr_contact_outbox_fixture values (1);

create function osr_private.role_for_current_user() returns text
 language sql stable security definer set search_path='' as $$
 select role from public.osr_admins_fixture where user_id=auth.uid()
$$;
create function osr_private.can_contact() returns boolean
 language sql stable security definer set search_path='' as $$
 select coalesce(osr_private.role_for_current_user()='owner',false)
 or exists(select 1 from public.osr_contact_staff_fixture where user_id=auth.uid())
$$;
grant execute on function osr_private.role_for_current_user(),osr_private.can_contact() to osr_contact_auth;

grant select on public.osr_inquiries_fixture,public.osr_contact_history_fixture,
 public.osr_contact_outbox_fixture,public.osr_contact_staff_fixture
 to osr_contact_anon,osr_contact_auth;
grant update on public.osr_inquiries_fixture to osr_contact_auth;
alter table public.osr_inquiries_fixture enable row level security;
alter table public.osr_contact_history_fixture enable row level security;
alter table public.osr_contact_outbox_fixture enable row level security;
alter table public.osr_contact_staff_fixture enable row level security;

-- Existing staff authorization conditions stay permissive and are never replaced.
create policy staff_read on public.osr_inquiries_fixture for select to osr_contact_auth
 using (osr_private.can_contact());
create policy staff_update on public.osr_inquiries_fixture for update to osr_contact_auth
 using (osr_private.can_contact()) with check (osr_private.can_contact());
create policy history_staff_read on public.osr_contact_history_fixture for select to osr_contact_auth
 using (osr_private.can_contact());
create policy outbox_staff_read on public.osr_contact_outbox_fixture for select to osr_contact_auth
 using (osr_private.can_contact());
create policy staff_self_read on public.osr_contact_staff_fixture for select to osr_contact_auth
 using (user_id=auth.uid() or osr_private.role_for_current_user()='owner');

-- PROPOSED future AAL2 conditions. These are not installed in live OSR.
create policy candidate_inquiries_read on public.osr_inquiries_fixture
 as restrictive for select to osr_contact_auth
 using ((select auth.jwt()->>'aal')='aal2');
create policy candidate_inquiries_update on public.osr_inquiries_fixture
 as restrictive for update to osr_contact_auth
 using ((select auth.jwt()->>'aal')='aal2')
 with check ((select auth.jwt()->>'aal')='aal2');
create policy candidate_history_read on public.osr_contact_history_fixture
 as restrictive for select to osr_contact_auth
 using ((select auth.jwt()->>'aal')='aal2');
create policy candidate_outbox_read on public.osr_contact_outbox_fixture
 as restrictive for select to osr_contact_auth
 using ((select auth.jwt()->>'aal')='aal2');
create policy candidate_staff_read on public.osr_contact_staff_fixture
 as restrictive for select to osr_contact_auth
 using ((select auth.jwt()->>'aal')='aal2');

set role osr_contact_anon;
set request.jwt.claims='{"aal":"aal1"}';
do $$
declare n int;
begin
 select count(*) into n from public.osr_inquiries_fixture;
 if n<>0 then raise exception 'anonymous inquiry data leaked'; end if;
 raise notice 'PASS anonymous inquiry data remains closed';
end$$;
reset role;

set role osr_contact_auth;
set request.jwt.claims='{"aal":"aal1","sub":"33333333-3333-4333-8333-333333333333"}';
do $$
declare n int;
begin
 select count(*) into n from public.osr_inquiries_fixture;
 if n<>0 then raise exception 'AAL1 contact staff inquiry read allowed'; end if;
 select count(*) into n from public.osr_contact_history_fixture;
 if n<>0 then raise exception 'AAL1 contact history read allowed'; end if;
 select count(*) into n from public.osr_contact_outbox_fixture;
 if n<>0 then raise exception 'AAL1 contact outbox read allowed'; end if;
 update public.osr_inquiries_fixture set status='closed' where id=1;
 get diagnostics n=row_count;
 if n<>0 then raise exception 'AAL1 contact staff UPDATE modified protected inquiry'; end if;
 raise notice 'PASS AAL1 contact staff data and write are blocked';
end$$;
reset role;

set role osr_contact_auth;
set request.jwt.claims='{"aal":"aal2","sub":"33333333-3333-4333-8333-333333333333"}';
do $$
declare n int;
begin
 select count(*) into n from public.osr_inquiries_fixture;
 if n<>1 then raise exception 'AAL2 contact staff cannot read inquiry'; end if;
 select count(*) into n from public.osr_contact_history_fixture;
 if n<>1 then raise exception 'AAL2 contact history denied'; end if;
 select count(*) into n from public.osr_contact_outbox_fixture;
 if n<>1 then raise exception 'AAL2 contact outbox denied'; end if;
 select count(*) into n from public.osr_contact_staff_fixture;
 if n<>1 then raise exception 'AAL2 contact staff cannot read self'; end if;
 update public.osr_inquiries_fixture set status='working' where id=1;
 get diagnostics n=row_count;
 if n<>1 then raise exception 'AAL2 contact staff UPDATE denied'; end if;
 raise notice 'PASS AAL2 contact staff read and write preserve existing staff authorization';
end$$;
reset role;

set role osr_contact_auth;
set request.jwt.claims='{"aal":"aal2","sub":"22222222-2222-4222-8222-222222222222"}';
do $$
declare n int;
begin
 select count(*) into n from public.osr_inquiries_fixture;
 if n<>0 then raise exception 'AAL2 non-staff editor leaked inquiry'; end if;
 update public.osr_inquiries_fixture set status='closed' where id=1;
 get diagnostics n=row_count;
 if n<>0 then raise exception 'AAL2 non-staff editor modified inquiry'; end if;
 raise notice 'PASS AAL2 non-staff editor still has no contact permission';
end$$;
reset role;

set role osr_contact_auth;
set request.jwt.claims='{"aal":"aal2","sub":"11111111-1111-4111-8111-111111111111"}';
do $$
declare n int;
begin
 select count(*) into n from public.osr_inquiries_fixture;
 if n<>1 then raise exception 'AAL2 owner inquiry read denied'; end if;
 select count(*) into n from public.osr_contact_staff_fixture;
 if n<>1 then raise exception 'AAL2 owner contact staff read denied'; end if;
 raise notice 'PASS AAL2 owner preserves existing contact authorization';
end$$;
reset role;

do $$
declare n int;
begin
 select count(*) into n from pg_policies
 where schemaname='public' and tablename like 'osr_%_fixture' and permissive='PERMISSIVE';
 if n<>5 then raise exception 'existing permissive contact policies changed: %',n; end if;
 raise notice 'PASS original five permissive contact policies preserved';
end$$;
rollback;
