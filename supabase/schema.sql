-- Run this in the SQL Editor of the NEW UniSum Supabase project only.
-- Do not run it in the MTSL Intel project.
create extension if not exists vector with schema extensions;

create table if not exists public.document_chunks (
    id uuid primary key default gen_random_uuid(),
    session_id uuid not null,
    source_id uuid not null,
    source_type text not null check (source_type in ('pdf', 'website', 'youtube')),
    source_label text not null,
    content text not null,
    metadata jsonb not null default '{}'::jsonb,
    embedding extensions.vector(384) not null,
    created_at timestamptz not null default now()
);

create index if not exists document_chunks_embedding_hnsw_idx
    on public.document_chunks
    using hnsw (embedding extensions.vector_cosine_ops);

create index if not exists document_chunks_session_source_idx
    on public.document_chunks (session_id, source_id);

alter table public.document_chunks enable row level security;

-- The app uses the project service-role key only on the server, in Streamlit
-- secrets. Never expose it to browser code or commit it to GitHub.
-- No anon/authenticated policies are intentionally created.
-- Explicit table grants are required on Supabase projects where default
-- privileges do not automatically grant access to service_role.
revoke all on table public.document_chunks from anon, authenticated;
grant select, insert, update, delete on table public.document_chunks to service_role;

create or replace function public.match_document_chunks(
    query_embedding extensions.vector(384),
    match_count integer,
    filter_session_id uuid,
    filter_source_id uuid
)
returns table (
    id uuid,
    content text,
    metadata jsonb,
    similarity double precision
)
language sql
stable
set search_path = public, extensions
as $$
    select
        chunks.id,
        chunks.content,
        chunks.metadata,
        1 - (chunks.embedding <=> query_embedding) as similarity
    from public.document_chunks as chunks
    where chunks.session_id = filter_session_id
      and chunks.source_id = filter_source_id
    order by chunks.embedding <=> query_embedding
    limit greatest(1, least(match_count, 10));
$$;

revoke all on function public.match_document_chunks(
    extensions.vector, integer, uuid, uuid
) from public, anon, authenticated;
grant execute on function public.match_document_chunks(
    extensions.vector, integer, uuid, uuid
) to service_role;


-- Shared daily caps keep the public demo within free-tier quotas.
create table if not exists public.demo_daily_usage (
    usage_date date primary key,
    index_count integer not null default 0 check (index_count >= 0),
    question_count integer not null default 0 check (question_count >= 0)
);

alter table public.demo_daily_usage enable row level security;

revoke all on table public.demo_daily_usage from anon, authenticated;
grant select, insert, update, delete on table public.demo_daily_usage to service_role;

create or replace function public.consume_demo_quota(
    quota_kind text,
    daily_limit integer
)
returns boolean
language plpgsql
security definer
set search_path = public
as $$
declare
    utc_today date := (now() at time zone 'UTC')::date;
    allowed boolean := false;
begin
    if quota_kind not in ('index', 'question') or daily_limit < 1 then
        return false;
    end if;

    insert into public.demo_daily_usage (usage_date)
    values (utc_today)
    on conflict (usage_date) do nothing;

    if quota_kind = 'index' then
        update public.demo_daily_usage
        set index_count = index_count + 1
        where usage_date = utc_today and index_count < daily_limit
        returning true into allowed;
    else
        update public.demo_daily_usage
        set question_count = question_count + 1
        where usage_date = utc_today and question_count < daily_limit
        returning true into allowed;
    end if;

    return coalesce(allowed, false);
end;
$$;

revoke all on function public.consume_demo_quota(text, integer)
    from public, anon, authenticated;
grant execute on function public.consume_demo_quota(text, integer)
    to service_role;
