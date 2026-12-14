\set ON_ERROR_STOP on
\encoding UTF8

BEGIN;

CREATE TABLE IF NOT EXISTS asistencia.tipos_justificante (
    id BIGINT GENERATED ALWAYS AS IDENTITY,

    codigo VARCHAR(50) NOT NULL,

    nombre VARCHAR(120) NOT NULL,

    descripcion VARCHAR(400),

    requiere_documento BOOLEAN
        NOT NULL DEFAULT FALSE,

    requiere_numero_documento BOOLEAN
        NOT NULL DEFAULT FALSE,

    etiqueta_numero_documento VARCHAR(60),

    activo BOOLEAN
        NOT NULL DEFAULT TRUE,

    orden_visual SMALLINT
        NOT NULL DEFAULT 0,

    fecha_creacion TIMESTAMP WITH TIME ZONE
        NOT NULL DEFAULT CURRENT_TIMESTAMP,

    fecha_modificacion TIMESTAMP WITH TIME ZONE
        NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT pk_tipos_justificante
        PRIMARY KEY (id),

    CONSTRAINT uq_tipos_justificante_codigo
        UNIQUE (codigo),

    CONSTRAINT ck_tipos_justificante_codigo_formato
        CHECK (
            codigo = UPPER(BTRIM(codigo))
            AND codigo ~ '^[A-Z0-9_]+$'
        ),

    CONSTRAINT ck_tipos_justificante_nombre_no_vacio
        CHECK (
            BTRIM(nombre) <> ''
        ),

    CONSTRAINT ck_tipos_justificante_numero_consistente
        CHECK (
            requiere_numero_documento = FALSE
            OR requiere_documento = TRUE
        )
);


CREATE UNIQUE INDEX IF NOT EXISTS
    uq_tipos_justificante_nombre_normalizado
ON asistencia.tipos_justificante (
    LOWER(BTRIM(nombre))
);


INSERT INTO asistencia.tipos_justificante (
    codigo,
    nombre,
    descripcion,
    requiere_documento,
    requiere_numero_documento,
    etiqueta_numero_documento,
    activo,
    orden_visual
)
VALUES
    (
        'DIA_ECONOMICO',
        'Día(s) económico(s)',
        'Día(s) de descanso con goce de sueldo por derecho.',
        FALSE,
        FALSE,
        NULL,
        TRUE,
        1
    ),
    (
        'ENFERMEDAD',
        'Por enfermedad',
        'Ausencia por motivo de enfermedad. Requiere número de incapacidad.',
        TRUE,
        TRUE,
        'No. de Incap.',
        TRUE,
        2
    ),
    (
        'CUIDADOS_FAMILIARES',
        'Cuidados maternos o familiares',
        'Ausencia por cuidados maternos o familiares. Requiere número de comprobante.',
        TRUE,
        TRUE,
        'No. de Comp.',
        TRUE,
        3
    ),
    (
        'RETARDO',
        'Retardo(s)',
        'Llegada tardía a la jornada laboral (máximo 2 por quincena).',
        FALSE,
        FALSE,
        NULL,
        TRUE,
        4
    ),
    (
        'PERMISO_SALIDA',
        'Permiso de salir antes de la hora',
        'Autorización para retirarse antes del término de la jornada.',
        FALSE,
        FALSE,
        NULL,
        TRUE,
        5
    ),
    (
        'PERMISO_ENTRADA',
        'Permiso de entrar después de la hora',
        'Autorización para incorporarse después del inicio de la jornada.',
        FALSE,
        FALSE,
        NULL,
        TRUE,
        6
    ),
    (
        'REPOSICION_TIEMPO',
        'Reposición de tiempo',
        'Reposición de tiempo laborado. Requiere oficio y/o memorándum.',
        TRUE,
        FALSE,
        NULL,
        TRUE,
        7
    ),
    (
        'OTRO',
        'Otro(s)',
        'Incidencia no contemplada en las categorías anteriores.',
        FALSE,
        FALSE,
        NULL,
        TRUE,
        8
    )
ON CONFLICT (codigo)
DO UPDATE SET
    nombre               = EXCLUDED.nombre,
    descripcion          = EXCLUDED.descripcion,
    requiere_documento   = EXCLUDED.requiere_documento,
    requiere_numero_documento = EXCLUDED.requiere_numero_documento,
    etiqueta_numero_documento = EXCLUDED.etiqueta_numero_documento,
    activo               = EXCLUDED.activo,
    orden_visual         = EXCLUDED.orden_visual,
    fecha_modificacion   = CURRENT_TIMESTAMP;


COMMIT;
