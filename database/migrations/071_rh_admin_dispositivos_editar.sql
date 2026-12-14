\set ON_ERROR_STOP on
\encoding UTF8

BEGIN;

-- Permite a RH_ADMIN disparar sincronizaciones de marcaciones y hora
-- del reloj ZKTeco. Consultar ya existía; solo se activa editar.
UPDATE seguridad.permisos_rol
SET
    puede_editar = TRUE,
    fecha_modificacion = CURRENT_TIMESTAMP
WHERE rol_id    = (SELECT id FROM seguridad.roles   WHERE codigo = 'RH_ADMIN')
  AND modulo_id = (SELECT id FROM seguridad.modulos WHERE codigo = 'DISPOSITIVOS');

COMMIT;
