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
