-- Disposable PostgreSQL 17 storage MFA RLS rehearsal.
-- No real Supabase project is connected to this fixture. Entire transaction rolls back.
begin;
create schema auth;
create schema storage;
create function auth.jwt() returns jsonb language sql stable as $$
 select coalesce(nullif(current_setting('request.jwt.claims',true),''),'{}')::jsonb
$$;
create role osr_store_anon nologin;
create role osr_store_auth nologin;
grant usage on schema public,auth,storage to osr_store_anon,osr_store_auth;
grant execute on function auth.jwt() to osr_store_anon,osr_store_auth;

create table public.posts_fixture(id int primary key,status text not null,image_path text not null);
insert into public.posts_fixture values
 (1,'published','published-photo.jpg'),(2,'draft','draft-photo.jpg');
grant select on public.posts_fixture to osr_store_anon,osr_store_auth;
create table storage.objects_fixture(id int primary key,bucket_id text not null,name text not null);
insert into storage.objects_fixture values
 (1,'osr-media','published-photo.jpg'),
 (2,'osr-media','draft-photo.jpg'),
 (3,'other-bucket','other-file.jpg');
alter table storage.objects_fixture enable row level security;
grant select on storage.objects_fixture to osr_store_anon,osr_store_auth;
grant insert on storage.objects_fixture to osr_store_auth;

-- Model existing permissive read/insert privileges, preserving other buckets.
create policy osr_media_public_read on storage.objects_fixture for select
 to osr_store_anon,osr_store_auth
 using (bucket_id='osr-media' and exists (
   select 1 from public.posts_fixture p where p.image_path=name and p.status='published'
 ));
create policy osr_media_staff_read on storage.objects_fixture for select
 to osr_store_auth using (bucket_id='osr-media');
create policy other_bucket_read on storage.objects_fixture for select
 to osr_store_auth using (bucket_id='other-bucket');
create policy osr_media_staff_insert on storage.objects_fixture for insert
 to osr_store_auth with check (
  bucket_id='osr-media' and
  name~'^[0-9a-f-]{36}/[0-9a-f-]{36}[.]jpg$'
 );
create policy other_bucket_insert on storage.objects_fixture for insert
 to osr_store_auth with check (bucket_id='other-bucket');

-- Candidate additional restrictive policies scoped to osr-media only.
create policy candidate_media_privileged_read on storage.objects_fixture
 as restrictive for select to osr_store_auth
 using (bucket_id <> 'osr-media'
   or exists (select 1 from public.posts_fixture p
              where p.image_path=name and p.status='published')
   or (select auth.jwt()->>'aal')='aal2');
create policy candidate_media_upload on storage.objects_fixture
 as restrictive for insert to osr_store_auth
 with check (bucket_id <> 'osr-media' or (select auth.jwt()->>'aal')='aal2');

set role osr_store_anon;
set request.jwt.claims='{"aal":"aal1"}';
do $$
declare n int;
begin
 select count(*) into n from storage.objects_fixture;
 if n<>1 then raise exception 'anon image read mismatch: %',n; end if;
 raise notice 'PASS anonymous visitor reads published OSR image only';
end$$;
reset role;

set role osr_store_auth;
set request.jwt.claims='{"aal":"aal1"}';
do $$
declare n int; blocked boolean:=false;
begin
 select count(*) into n from storage.objects_fixture;
 if n<>2 then raise exception 'AAL1 should read public image and unrelated bucket, found %',n; end if;
 begin
  insert into storage.objects_fixture values
   (4,'osr-media','11111111-1111-4111-8111-111111111111/22222222-2222-4222-8222-222222222222.jpg');
 exception when insufficient_privilege then blocked:=true;
 end;
 if not blocked then raise exception 'AAL1 uploaded OSR media unexpectedly'; end if;
 insert into storage.objects_fixture values (5,'other-bucket','unrelated-new-file.jpg');
 raise notice 'PASS AAL1 hides draft media and blocks upload without affecting other bucket';
end$$;
reset role;

set role osr_store_auth;
set request.jwt.claims='{"aal":"aal2"}';
do $$
declare n int;
begin
 select count(*) into n from storage.objects_fixture;
 if n<>4 then raise exception 'AAL2 expected published, draft, and two unrelated objects, got %',n; end if;
 insert into storage.objects_fixture values
   (6,'osr-media','11111111-1111-4111-8111-111111111111/22222222-2222-4222-8222-222222222222.jpg');
 raise notice 'PASS AAL2 reads draft OSR media and uploads with original path restrictions';
end$$;
reset role;

do $$
declare n int;
begin
 select count(*) into n from pg_policies
 where schemaname='storage' and tablename='objects_fixture' and permissive='PERMISSIVE';
 if n<>5 then raise exception 'existing storage permissions changed: %',n; end if;
 raise notice 'PASS original permissive storage policies retained';
end$$;
rollback;
