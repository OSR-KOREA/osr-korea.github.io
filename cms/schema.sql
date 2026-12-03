
-- Apply only to a dedicated OSR CMS Supabase project. Review and test before enabling config.js.
begin;
create schema if not exists osr_private;
revoke all on schema osr_private from public;
grant usage on schema osr_private to anon,authenticated;
create table public.osr_admins(user_id uuid primary key references auth.users(id) on delete cascade,role text not null check(role in ('owner','editor')));
alter table public.osr_admins enable row level security;
create function osr_private.role_for_current_user() returns text language sql stable security definer set search_path='' as $$select role from public.osr_admins where user_id=auth.uid()$$;
revoke all on function osr_private.role_for_current_user() from public;
grant execute on function osr_private.role_for_current_user() to anon,authenticated;
create policy osr_admin_read on public.osr_admins for select to authenticated using(user_id=auth.uid() or osr_private.role_for_current_user()='owner');
create policy osr_editor_add on public.osr_admins for insert to authenticated with check(osr_private.role_for_current_user()='owner' and role='editor' and user_id<>auth.uid());
create policy osr_editor_remove on public.osr_admins for delete to authenticated using(osr_private.role_for_current_user()='owner' and role='editor' and user_id<>auth.uid());
revoke all on public.osr_admins from anon,authenticated;
grant select,insert,delete on public.osr_admins to authenticated;
create table public.osr_posts(
 id uuid primary key default gen_random_uuid(),kind text not null check(kind in ('event','media','notice')),title text not null check(length(trim(title)) between 1 and 200),event_date date not null,category text not null check(length(trim(category)) between 1 and 100),body text not null default '' check(length(body)<=10000),location text not null default '',organizer text not null default '',audience text not null default '',source_name text not null default '',source_url text not null default '' check(source_url='' or source_url ~* '^https?://[^[:space:]]+$'),image_path text, image_alt text not null default '',status text not null default 'draft' check(status in ('draft','published','archived')),pinned boolean not null default false,updated_at timestamptz not null default clock_timestamp(),
 check(kind<>'media' or (length(trim(source_name))>0 and source_url<>'')),
 check(kind='media' or length(trim(body))>0),
 check(image_path is null or (kind='event' and image_path ~ ('^'||id::text||'/[0-9a-f-]{36}\\.jpg$')))
);
alter table public.osr_posts enable row level security;
create index osr_posts_public_idx on public.osr_posts(kind,status,event_date desc);
create index osr_posts_image_idx on public.osr_posts(image_path) where image_path is not null;
create policy osr_post_public on public.osr_posts for select to anon,authenticated using(status='published' and (kind<>'notice' or event_date <= (now() at time zone 'Asia/Seoul')::date));
create policy osr_post_staff_read on public.osr_posts for select to authenticated using(osr_private.role_for_current_user() in ('owner','editor'));
create policy osr_post_staff_insert on public.osr_posts for insert to authenticated with check(osr_private.role_for_current_user() in ('owner','editor'));
create policy osr_post_staff_update on public.osr_posts for update to authenticated using(osr_private.role_for_current_user() in ('owner','editor')) with check(osr_private.role_for_current_user() in ('owner','editor'));
create policy osr_post_owner_delete on public.osr_posts for delete to authenticated using(osr_private.role_for_current_user()='owner' and status='archived');
revoke all on public.osr_posts from anon,authenticated;
grant select on public.osr_posts to anon,authenticated;
grant insert,update,delete on public.osr_posts to authenticated;
create table public.osr_audit(id bigint generated always as identity primary key,actor uuid,object_id text not null,operation text not null,changed_at timestamptz not null default clock_timestamp(),before_data jsonb,after_data jsonb);
alter table public.osr_audit enable row level security;
create policy osr_audit_read on public.osr_audit for select to authenticated using(osr_private.role_for_current_user() in ('owner','editor'));
revoke all on public.osr_audit from anon,authenticated;
grant select on public.osr_audit to authenticated;
create function osr_private.touch() returns trigger language plpgsql set search_path='' as $$begin if new.id<>old.id or new.kind<>old.kind then raise exception 'immutable identity';end if;new.updated_at=clock_timestamp();return new;end$$;
create trigger osr_touch before update on public.osr_posts for each row execute function osr_private.touch();
create function osr_private.log_change() returns trigger language plpgsql security definer set search_path='' as $$declare b jsonb; a jsonb;begin if tg_op<>'INSERT' then b=to_jsonb(old);end if;if tg_op<>'DELETE' then a=to_jsonb(new);end if;insert into public.osr_audit(actor,object_id,operation,before_data,after_data) values(auth.uid(),coalesce(a->>'id',b->>'id',a->>'user_id',b->>'user_id'),tg_table_name||':'||tg_op,b,a);return null;end$$;
revoke all on function osr_private.log_change() from public;
create trigger osr_post_audit after insert or update or delete on public.osr_posts for each row execute function osr_private.log_change();
create trigger osr_admin_audit after insert or update or delete on public.osr_admins for each row execute function osr_private.log_change();
insert into storage.buckets(id,name,public,file_size_limit,allowed_mime_types) values('osr-media','osr-media',false,2097152,array['image/jpeg']);
create policy osr_media_staff_insert on storage.objects for insert to authenticated with check(bucket_id='osr-media' and osr_private.role_for_current_user() in ('owner','editor') and name ~ '^[0-9a-f-]{36}/[0-9a-f-]{36}\\.jpg$');
create policy osr_media_staff_read on storage.objects for select to authenticated using(bucket_id='osr-media' and osr_private.role_for_current_user() in ('owner','editor'));
create policy osr_media_public_read on storage.objects for select to anon,authenticated using(bucket_id='osr-media' and exists(select 1 from public.osr_posts p where p.image_path=storage.objects.name and p.status='published'));
commit;
