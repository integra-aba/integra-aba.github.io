-- Integra ABA: tabela da sincronização + regras de segurança
-- Cole tudo no SQL Editor do Supabase e clique em Run.

create table if not exists public.items (
  user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  id text not null,
  updated bigint not null default 0,
  gone boolean not null default false,
  data jsonb,
  synced_at timestamptz not null default now(),
  primary key (user_id, id)
);
create index if not exists items_user_synced on public.items (user_id, synced_at);

grant select, insert, update, delete on public.items to authenticated;
alter table public.items enable row level security;
drop policy if exists "cada um so ve o seu" on public.items;
create policy "cada um so ve o seu" on public.items for all to authenticated
  using (user_id = (select auth.uid())) with check (user_id = (select auth.uid()));

-- marca a hora no servidor e nunca deixa uma versão mais velha apagar uma mais nova
create or replace function public.items_touch() returns trigger
language plpgsql set search_path = '' as $$
begin
  if tg_op = 'UPDATE' and new.updated < old.updated then
    return old;
  end if;
  new.synced_at := clock_timestamp();
  return new;
end $$;
drop trigger if exists items_touch on public.items;
create trigger items_touch before insert or update on public.items
  for each row execute function public.items_touch();

-- arquivos (PDFs e vídeos de estudo), também criptografados no aparelho
insert into storage.buckets (id, name, public) values ('files', 'files', false)
  on conflict (id) do nothing;
drop policy if exists "arquivos: so os seus (ler)" on storage.objects;
drop policy if exists "arquivos: so os seus (enviar)" on storage.objects;
drop policy if exists "arquivos: so os seus (trocar)" on storage.objects;
drop policy if exists "arquivos: so os seus (apagar)" on storage.objects;
create policy "arquivos: so os seus (ler)" on storage.objects for select to authenticated
  using (bucket_id = 'files' and (storage.foldername(name))[1] = (select auth.uid())::text);
create policy "arquivos: so os seus (enviar)" on storage.objects for insert to authenticated
  with check (bucket_id = 'files' and (storage.foldername(name))[1] = (select auth.uid())::text);
create policy "arquivos: so os seus (trocar)" on storage.objects for update to authenticated
  using (bucket_id = 'files' and (storage.foldername(name))[1] = (select auth.uid())::text);
create policy "arquivos: so os seus (apagar)" on storage.objects for delete to authenticated
  using (bucket_id = 'files' and (storage.foldername(name))[1] = (select auth.uid())::text);
