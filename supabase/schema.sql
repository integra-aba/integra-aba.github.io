-- =====================================================================
-- Integra ABA: estrutura do banco no Supabase
-- Rodar uma vez em: Supabase > SQL Editor > New query > colar tudo > Run
--
-- Os dados chegam criptografados do aparelho (iv + ct). O banco guarda
-- só texto embaralhado: nem quem administra o Supabase consegue ler.
-- Cada usuário só enxerga as próprias linhas (Row Level Security).
-- =====================================================================

-- 1) Itens do app (pacientes, relatórios, agenda, supervisões...)
create table if not exists public.items (
  user_id   uuid        not null default auth.uid() references auth.users(id) on delete cascade,
  id        text        not null,
  updated   bigint      not null,                 -- horário da edição no aparelho (ms)
  deleted   boolean     not null default false,
  iv        text        not null,                 -- vetor da criptografia
  ct        text        not null,                 -- conteúdo criptografado
  server_ts timestamptz not null default now(),   -- quando chegou ao servidor (para sincronizar)
  primary key (user_id, id)
);
create index if not exists items_user_ts on public.items (user_id, server_ts);

-- Marca o horário de chegada e protege contra uma versão mais antiga
-- sobrescrever uma mais nova (vale a última edição).
create or replace function public.items_before_write() returns trigger
language plpgsql as $$
begin
  if tg_op = 'UPDATE' and new.updated < old.updated then
    return old;            -- ignora a versão mais antiga
  end if;
  new.server_ts := clock_timestamp();
  return new;
end $$;

drop trigger if exists items_before_write on public.items;
create trigger items_before_write
  before insert or update on public.items
  for each row execute function public.items_before_write();

alter table public.items enable row level security;
drop policy if exists items_own on public.items;
create policy items_own on public.items
  for all using (auth.uid() = user_id) with check (auth.uid() = user_id);

-- 2) Cofre de chaves: a chave dos dados, embrulhada pelo PIN e pelo
--    código de recuperação. Sem o PIN ou o código, ela não abre.
create table if not exists public.vault (
  user_id    uuid primary key default auth.uid() references auth.users(id) on delete cascade,
  salt       text  not null,
  rsalt      text  not null,
  wp         jsonb not null,
  wr         jsonb not null,
  updated_at timestamptz not null default now()
);
alter table public.vault enable row level security;
drop policy if exists vault_own on public.vault;
create policy vault_own on public.vault
  for all using (auth.uid() = user_id) with check (auth.uid() = user_id);

-- 3) Arquivos de estudo (PDFs, imagens), também criptografados.
--    Pasta de cada usuário: files/<id do usuário>/...
insert into storage.buckets (id, name, public, file_size_limit)
values ('files', 'files', false, 52428800)          -- até 50 MB por arquivo
on conflict (id) do nothing;

drop policy if exists files_own_select on storage.objects;
drop policy if exists files_own_insert on storage.objects;
drop policy if exists files_own_update on storage.objects;
drop policy if exists files_own_delete on storage.objects;
create policy files_own_select on storage.objects for select
  using (bucket_id = 'files' and (storage.foldername(name))[1] = auth.uid()::text);
create policy files_own_insert on storage.objects for insert
  with check (bucket_id = 'files' and (storage.foldername(name))[1] = auth.uid()::text);
create policy files_own_update on storage.objects for update
  using (bucket_id = 'files' and (storage.foldername(name))[1] = auth.uid()::text);
create policy files_own_delete on storage.objects for delete
  using (bucket_id = 'files' and (storage.foldername(name))[1] = auth.uid()::text);
