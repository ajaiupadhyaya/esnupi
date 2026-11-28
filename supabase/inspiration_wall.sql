-- /inspiration — the wall of pictures.
--
-- Anyone can look; only listed editors can add, caption or remove pictures.
-- Paste the whole file into the Supabase SQL editor and run it. It is safe to
-- run again.
--
-- After running it, once:
--   1. Authentication → Sign In / Providers → turn OFF "Allow new users to sign up".
--      (Without this, anyone could sign up — they still couldn't edit the wall,
--      but there's no reason to have accounts lying around.)
--   2. Authentication → Users → "Add user" → "Create new user" with your email
--      and a password. Tick "Auto Confirm User".
--   3. Make that user an editor (replace the email):
--        insert into esnupi_private.inspiration_editors (user_id)
--        select id from auth.users where email = 'you@example.com'
--        on conflict do nothing;
begin;

-- ---------------------------------------------------------------- editors --

create schema if not exists esnupi_private;
revoke all on schema esnupi_private from public, anon, authenticated;

create table if not exists esnupi_private.inspiration_editors (
  user_id uuid primary key references auth.users (id) on delete cascade,
  added_at timestamptz not null default now()
);
revoke all on esnupi_private.inspiration_editors from public, anon, authenticated;

-- SECURITY DEFINER so RLS policies (which run as the caller) can consult the
-- private table without the caller being granted access to it. The page also
-- calls it as an RPC to decide whether to show the editing controls.
create or replace function public.is_inspiration_editor()
returns boolean
language sql
stable
security definer
set search_path = pg_catalog
as $$
  select exists (
    select 1 from esnupi_private.inspiration_editors where user_id = auth.uid()
  );
$$;
revoke all on function public.is_inspiration_editor() from public;
grant execute on function public.is_inspiration_editor() to anon, authenticated;

-- ------------------------------------------------------------------ items --

create table if not exists public.inspiration_items (
  id uuid primary key default gen_random_uuid(),
  storage_path text not null unique
    check (storage_path ~ '^[A-Za-z0-9/_.-]{1,200}$'),
  width integer check (width between 1 and 20000),
  height integer check (height between 1 and 20000),
  blurb text not null default '' check (char_length(blurb) <= 2000),
  created_at timestamptz not null default now()
);
create index if not exists inspiration_items_created_at_idx
  on public.inspiration_items (created_at desc);

alter table public.inspiration_items enable row level security;

revoke all on public.inspiration_items from public, anon, authenticated;
grant select on public.inspiration_items to anon, authenticated;
grant insert, update, delete on public.inspiration_items to authenticated;

drop policy if exists "inspiration read" on public.inspiration_items;
create policy "inspiration read" on public.inspiration_items
  for select to anon, authenticated using (true);

drop policy if exists "inspiration insert" on public.inspiration_items;
create policy "inspiration insert" on public.inspiration_items
  for insert to authenticated with check (public.is_inspiration_editor());

drop policy if exists "inspiration update" on public.inspiration_items;
create policy "inspiration update" on public.inspiration_items
  for update to authenticated
  using (public.is_inspiration_editor())
  with check (public.is_inspiration_editor());

drop policy if exists "inspiration delete" on public.inspiration_items;
create policy "inspiration delete" on public.inspiration_items
  for delete to authenticated using (public.is_inspiration_editor());

-- ---------------------------------------------------------------- storage --

-- Public bucket: files are readable by URL without a policy. Nothing here
-- grants listing, so the bucket can't be enumerated through the API.
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values (
  'inspiration', 'inspiration', true, 15728640,
  array['image/webp', 'image/jpeg', 'image/png', 'image/gif', 'image/avif']
)
on conflict (id) do update set
  public = excluded.public,
  file_size_limit = excluded.file_size_limit,
  allowed_mime_types = excluded.allowed_mime_types;

drop policy if exists "inspiration upload" on storage.objects;
create policy "inspiration upload" on storage.objects
  for insert to authenticated
  with check (bucket_id = 'inspiration' and public.is_inspiration_editor());

-- Storage deletes need SELECT as well as DELETE. Editors only, so visitors
-- still can't list the bucket.
drop policy if exists "inspiration editor read" on storage.objects;
create policy "inspiration editor read" on storage.objects
  for select to authenticated
  using (bucket_id = 'inspiration' and public.is_inspiration_editor());

drop policy if exists "inspiration remove" on storage.objects;
create policy "inspiration remove" on storage.objects
  for delete to authenticated
  using (bucket_id = 'inspiration' and public.is_inspiration_editor());

commit;
