UPDATE usuarios
SET senha_hash = '$2b$12$5gGVBhAfL0xd4fQiwmJX2ue/aJ3kdBmoMBlx6qo1f/NdlwKEFGpGC' 
WHERE usuario = 'admin';

COMMIT;