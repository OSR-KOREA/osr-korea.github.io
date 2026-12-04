-- OSR V1.8 RLS normalization
-- Applied to Supabase migration history as 20261204165155 / normalize_osr_rls_policies_v18.
-- Purpose: remove per-row auth helper evaluation warnings and duplicate permissive SELECT policies
-- without changing the public/staff access model.

drop policy if exists osr_admin_read on public.osr_admins;
create policy osr_admin_read
on public.osr_admins
for select
to authenticated
using (
  user_id = (select auth.uid())
  or (select osr_private.role_for_current_user()) = 'owner'
);

drop policy if exists osr_editor_add on public.osr_admins;
create policy osr_editor_add
on public.osr_admins
for insert
to authenticated
with check (
  (select osr_private.role_for_current_user()) = 'owner'
  and role = 'editor'
  and user_id <> (select auth.uid())
);

drop policy if exists osr_editor_remove on public.osr_admins;
create policy osr_editor_remove
on public.osr_admins
for delete
to authenticated
using (
  (select osr_private.role_for_current_user()) = 'owner'
  and role = 'editor'
  and user_id <> (select auth.uid())
);

drop policy if exists osr_contact_staff_self on public.osr_contact_staff;
create policy osr_contact_staff_self
on public.osr_contact_staff
for select
to authenticated
using (
  user_id = (select auth.uid())
  or (select osr_private.role_for_current_user()) = 'owner'
);

drop policy if exists osr_post_public on public.osr_posts;
drop policy if exists osr_post_staff_read on public.osr_posts;

create policy osr_post_anon_read
on public.osr_posts
for select
to anon
using (
  status = 'published'
  and (
    kind <> 'notice'
    or event_date <= ((now() at time zone 'Asia/Seoul')::date)
  )
);

create policy osr_post_authenticated_read
on public.osr_posts
for select
to authenticated
using (
  (
    status = 'published'
    and (
      kind <> 'notice'
      or event_date <= ((now() at time zone 'Asia/Seoul')::date)
    )
  )
  or (
    (select osr_private.role_for_current_user()) = any (array['owner'::text,'editor'::text])
  )
);
