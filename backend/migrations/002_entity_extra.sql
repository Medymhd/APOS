ALTER TABLE personas RENAME COLUMN IF EXISTS metadata TO entity_extra;
ALTER TABLE platforms RENAME COLUMN IF EXISTS metadata TO entity_extra;
ALTER TABLE contents RENAME COLUMN IF EXISTS metadata TO entity_extra;
ALTER TABLE revenues RENAME COLUMN IF EXISTS metadata TO entity_extra;
ALTER TABLE persona_knowledge RENAME COLUMN IF EXISTS metadata TO entity_extra;
ALTER TABLE sub_agents RENAME COLUMN IF EXISTS metadata TO entity_extra;
ALTER TABLE webhooks RENAME COLUMN IF EXISTS metadata TO entity_extra;
