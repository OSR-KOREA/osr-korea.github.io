
-- Apply only AFTER cms/schema.sql and cms/contact-schema.sql in dedicated OSR CMS.
-- Do not schedule purge or enable metrics until approved privacy/retention policy.
begin;
alter table public.osr_inquiries add column legal_hold boolean not null default false;
create index osr_inquiry_purge_idx on public.osr_inquiries(closed_at) where status in ('answered','closed') and not legal_hold;
create table public.osr_purge_log(id uuid primary key default gen_random_uuid(),run_at timestamptz not null default now(),purged_count integer not null check(purged_count>=0));
alter table public.osr_purge_log enable row level security;
revoke all on public.osr_purge_log from anon,authenticated;
grant select on public.osr_purge_log to authenticated;
grant all on public.osr_purge_log to service_role;
create policy osr_purge_log_owner on public.osr_purge_log for select to authenticated using(osr_private.role_for_current_user()='owner');
create function public.osr_purge_expired() returns integer language plpgsql security invoker set search_path='' as $$
declare n int;
begin
delete from public.osr_inquiries where status in ('answered','closed') and closed_at<now()-interval '90 days' and not legal_hold;
get diagnostics n=row_count;
insert into public.osr_purge_log(purged_count) values(n);
return n;
end$$;
revoke all on function public.osr_purge_expired() from public,anon,authenticated;
grant execute on function public.osr_purge_expired() to service_role;
create table public.osr_daily_views(day date not null,path text not null check(path ~ '^/([a-z-]+/)*$' and length(path)<=120),views bigint not null default 0 check(views>=0),primary key(day,path));
alter table public.osr_daily_views enable row level security;
revoke all on public.osr_daily_views from anon,authenticated;
grant select on public.osr_daily_views to authenticated;
grant all on public.osr_daily_views to service_role;
create policy osr_metrics_owner on public.osr_daily_views for select to authenticated using(osr_private.role_for_current_user()='owner');
create function public.osr_count_view(p_path text) returns void language plpgsql security invoker set search_path='' as $$
begin
if p_path not in ('/','/about/','/greeting/','/history/','/roadmap/','/members/','/members/nodeul-kim/','/members/sim/','/members/jeong/','/members/jo/','/members/gwon/','/fields/','/fields/outdoor/','/fields/education/','/fields/disaster/','/fields/digital/','/projects/','/events/','/media/','/library/','/communication/','/notices/','/usage/','/sitemap/','/safety/','/partners/','/faq/','/privacy/') then raise exception 'invalid path';end if;
insert into public.osr_daily_views(day,path,views) values((now() at time zone 'Asia/Seoul')::date,p_path,1) on conflict(day,path) do update set views=public.osr_daily_views.views+1;
end$$;
revoke all on function public.osr_count_view(text) from public,anon,authenticated;
grant execute on function public.osr_count_view(text) to service_role;
commit;
