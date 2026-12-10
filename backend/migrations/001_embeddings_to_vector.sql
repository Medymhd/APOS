CREATE EXTENSION IF NOT EXISTS vector;

ALTER TABLE conversation_memory ADD COLUMN embedding_vector vector(1536);
UPDATE conversation_memory
SET embedding_vector = (
    SELECT array_agg(value::float)
    FROM jsonb_array_elements_text(embedding)
)::vector
WHERE embedding IS NOT NULL;
ALTER TABLE conversation_memory DROP COLUMN embedding;
ALTER TABLE conversation_memory RENAME COLUMN embedding_vector TO embedding;

ALTER TABLE persona_knowledge ADD COLUMN embedding_vector vector(1536);
UPDATE persona_knowledge
SET embedding_vector = (
    SELECT array_agg(value::float)
    FROM jsonb_array_elements_text(embedding)
)::vector
WHERE embedding IS NOT NULL;
ALTER TABLE persona_knowledge DROP COLUMN embedding;
ALTER TABLE persona_knowledge RENAME COLUMN embedding_vector TO embedding;
