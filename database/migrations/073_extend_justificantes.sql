\set ON_ERROR_STOP on
\encoding UTF8

BEGIN;

-- Agrega tipo_justificante_id, numero_documento y fecha_incidencia
-- a asistencia.justificantes para soportar el flujo del formulario
-- oficial de Justificación de Incidencias del Personal (DAE / IPN).

ALTER TABLE asistencia.justificantes
    ADD COLUMN IF NOT EXISTS tipo_justificante_id BIGINT,
    ADD COLUMN IF NOT EXISTS numero_documento VARCHAR(80),
    ADD COLUMN IF NOT EXISTS fecha_incidencia DATE;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'fk_justificantes_tipo'
          AND conrelid = 'asistencia.justificantes'::regclass
    ) THEN
        ALTER TABLE asistencia.justificantes
            ADD CONSTRAINT fk_justificantes_tipo
                FOREIGN KEY (tipo_justificante_id)
                REFERENCES asistencia.tipos_justificante (id)
                ON UPDATE RESTRICT
                ON DELETE RESTRICT;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'ck_justificantes_numero_documento_no_vacio'
          AND conrelid = 'asistencia.justificantes'::regclass
    ) THEN
        ALTER TABLE asistencia.justificantes
            ADD CONSTRAINT ck_justificantes_numero_documento_no_vacio
                CHECK (
                    numero_documento IS NULL
                    OR BTRIM(numero_documento) <> ''
                );
    END IF;
END $$;


CREATE INDEX IF NOT EXISTS
    ix_justificantes_tipo
ON asistencia.justificantes (
    tipo_justificante_id
);


CREATE INDEX IF NOT EXISTS
    ix_justificantes_fecha_incidencia
ON asistencia.justificantes (
    fecha_incidencia
);


COMMIT;
