
-- Apply AFTER cms/schema.sql, only to OSR CMS.
begin;
create table public.osr_contact_staff(user_id uuid primary key references public.osr_admins(user_id) on delete cascade);
alter table public.osr_contact_staff enable row level security;
revoke all on public.osr_contact_staff from anon,authenticated;
grant select on public.osr_contact_staff to authenticated;
create policy osr_contact_staff_self on public.osr_contact_staff for select to authenticated using(user_id=auth.uid() or osr_private.role_for_current_user()='owner');
create function osr_private.can_contact() returns boolean language sql stable security definer set search_path='' as $$select coalesce(osr_private.role_for_current_user()='owner',false) or exists(select 1 from public.osr_contact_staff where user_id=auth.uid())$$;
revoke all on function osr_private.can_contact() from public;
grant execute on function osr_private.can_contact() to authenticated;
create table public.osr_inquiries(id uuid primary key default gen_random_uuid(),request_id uuid not null unique,receipt text not null unique,category text not null check(category in ('일반 문의','안전교육 및 강의 요청','연구 및 전문가 자문','기관 협력 및 업무협약','RE:CARE 관련 의견','기타 제안')),name text not null check(length(trim(name)) between 1 and 60),organization text not null default '' check(length(organization)<=100),email text not null check(length(email) between 3 and 254),phone text not null default '' check(length(phone)<=30),title text not null check(length(trim(title)) between 1 and 150),body text not null check(length(trim(body)) between 1 and 3000),consent_version text not null check(consent_version='v1.7.0'),created_at timestamptz not null default now(),updated_at timestamptz not null default now(),status text not null default 'new' check(status in ('new','working','answered','closed')),note text not null default '' check(length(note)<=2000),closed_at timestamptz);
alter table public.osr_inquiries enable row level security;
revoke all on public.osr_inquiries from anon,authenticated;
grant select,update(status,note) on public.osr_inquiries to authenticated;
grant all on public.osr_inquiries to service_role;
create policy osr_inquiry_staff_read on public.osr_inquiries for select to authenticated using(osr_private.can_contact());
create policy osr_inquiry_staff_update on public.osr_inquiries for update to authenticated using(osr_private.can_contact()) with check(osr_private.can_contact());
create table public.osr_contact_outbox(id uuid primary key default gen_random_uuid(),inquiry_id uuid not null references public.osr_inquiries(id) on delete cascade,kind text not null check(kind in ('new','reminder')),state text not null default 'pending' check(state in ('pending','sending','sent','failed','cancelled')),attempts int not null default 0,available_at timestamptz not null default now(),lease_until timestamptz,sent_at timestamptz,last_error text,unique(inquiry_id,kind));
alter table public.osr_contact_outbox enable row level security;
revoke all on public.osr_contact_outbox from anon,authenticated;
grant select on public.osr_contact_outbox to authenticated;
grant all on public.osr_contact_outbox to service_role;
create policy osr_outbox_staff_read on public.osr_contact_outbox for select to authenticated using(osr_private.can_contact());
create table public.osr_contact_history(id uuid primary key default gen_random_uuid(),inquiry_id uuid not null references public.osr_inquiries(id) on delete cascade,actor uuid,changed_at timestamptz not null default now(),old_status text,new_status text not null);
alter table public.osr_contact_history enable row level security;
revoke all on public.osr_contact_history from anon,authenticated;
grant select on public.osr_contact_history to authenticated;
grant all on public.osr_contact_history to service_role;
create policy osr_history_staff_read on public.osr_contact_history for select to authenticated using(osr_private.can_contact());
create index osr_contact_pending on public.osr_contact_outbox(state,available_at);
create index osr_inquiries_created on public.osr_inquiries(created_at desc);
create index osr_contact_history_inquiry on public.osr_contact_history(inquiry_id);
create function osr_private.contact_touch() returns trigger language plpgsql set search_path='' as $$begin new.updated_at=clock_timestamp();if new.status in ('closed','answered') then new.closed_at=coalesce(old.closed_at,clock_timestamp());else new.closed_at=null;end if;return new;end$$;
create trigger osr_contact_touch before update on public.osr_inquiries for each row execute function osr_private.contact_touch();
create function osr_private.contact_history() returns trigger language plpgsql security definer set search_path='' as $$begin if tg_op='INSERT' then insert into public.osr_contact_history(inquiry_id,actor,new_status) values(new.id,auth.uid(),new.status);else insert into public.osr_contact_history(inquiry_id,actor,old_status,new_status) values(new.id,auth.uid(),old.status,new.status);end if;return null;end$$;
revoke all on function osr_private.contact_history() from public;
create trigger osr_contact_history after insert or update on public.osr_inquiries for each row execute function osr_private.contact_history();
create function public.osr_receive_contact(p_request_id uuid,p_category text,p_name text,p_organization text,p_email text,p_phone text,p_title text,p_body text) returns text language plpgsql security invoker set search_path='' as $$
declare v_id uuid;v_receipt text;
begin
insert into public.osr_inquiries(request_id,receipt,category,name,organization,email,phone,title,body,consent_version)
values(p_request_id,'OSR-'||to_char(now() at time zone 'Asia/Seoul','YYYYMMDD')||'-'||upper(substr(replace(gen_random_uuid()::text,'-',''),1,12)),p_category,p_name,p_organization,p_email,p_phone,p_title,p_body,'v1.7.0')
on conflict(request_id) do nothing returning id,receipt into v_id,v_receipt;
if v_id is null then select id,receipt into v_id,v_receipt from public.osr_inquiries where request_id=p_request_id;return v_receipt;end if;
insert into public.osr_contact_outbox(inquiry_id,kind,available_at) values(v_id,'new',now()),(v_id,'reminder',now()+interval '24 hours');
return v_receipt;
end$$;
revoke all on function public.osr_receive_contact(uuid,text,text,text,text,text,text,text) from public,anon,authenticated;
grant execute on function public.osr_receive_contact(uuid,text,text,text,text,text,text,text) to service_role;
create function public.osr_claim_contact(p_receipt text default null) returns table(job_id uuid,job_kind text,receipt text,category text,attempt_no int) language plpgsql security invoker set search_path='' as $$
begin
update public.osr_contact_outbox o set state='cancelled',lease_until=null where o.kind='reminder' and o.state in ('pending','sending') and exists(select 1 from public.osr_inquiries i where i.id=o.inquiry_id and i.status in ('answered','closed'));
update public.osr_contact_outbox o set state='failed',last_error='retry_limit',lease_until=null where o.attempts>=5 and (o.state='pending' or (o.state='sending' and o.lease_until<now()));
return query with picked as (select o.id from public.osr_contact_outbox o join public.osr_inquiries i on i.id=o.inquiry_id where (p_receipt is null or i.receipt=p_receipt) and o.available_at<=now() and o.attempts<5 and (o.state='pending' or (o.state='sending' and o.lease_until<now())) and (o.kind='new' or i.status in ('new','working')) order by o.available_at limit 5 for update of o skip locked), updated as (update public.osr_contact_outbox o set state='sending',attempts=o.attempts+1,lease_until=now()+interval '2 minutes' from picked where o.id=picked.id returning o.*) select u.id,u.kind,i.receipt,i.category,u.attempts from updated u join public.osr_inquiries i on i.id=u.inquiry_id;
end$$;
revoke all on function public.osr_claim_contact(text) from public,anon,authenticated;
grant execute on function public.osr_claim_contact(text) to service_role;
commit;
