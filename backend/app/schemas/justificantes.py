"""
Schemas Pydantic para el módulo de justificantes.
"""

from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, Field


class JustificanteListItem(BaseModel):
    id: int
    empleado_id: int
    codigo_empleado: str
    nombre_empleado: str
    departamento: str | None = None
    tipo_justificante_id: int | None = None
    tipo_justificante_codigo: str | None = None
    tipo_justificante_nombre: str | None = None
    folio: str | None = None
    motivo: str
    fecha_incidencia: date | None = None
    numero_documento: str | None = None
    dias_solicitados: int
    dias_aprobados: int
    estatus: str
    fecha_solicitud: datetime
    fecha_revision: datetime | None = None


class JustificanteDetailResponse(BaseModel):
    id: int
    empleado_id: int
    codigo_empleado: str
    nombre_empleado: str
    departamento: str | None = None
    tipo_justificante_id: int | None = None
    tipo_justificante_codigo: str | None = None
    tipo_justificante_nombre: str | None = None
    requiere_documento: bool = False
    requiere_numero_documento: bool = False
    etiqueta_numero_documento: str | None = None
    folio: str | None = None
    motivo: str
    descripcion: str | None = None
    fecha_incidencia: date | None = None
    numero_documento: str | None = None
    dias_solicitados: int
    dias_aprobados: int
    puntos_solicitados: int
    puntos_aprobados: int
    documento_url: str | None = None
    estatus: str
    solicitado_por_usuario_id: int | None = None
    revisado_por_usuario_id: int | None = None
    fecha_solicitud: datetime
    fecha_revision: datetime | None = None
    comentario_revision: str | None = None
    fecha_creacion: datetime | None = None
    fecha_modificacion: datetime | None = None


class JustificanteCreateRequest(BaseModel):
    empleado_id: int
    tipo_justificante_id: int
    fecha_incidencia: date
    dias_solicitados: int = Field(default=1, ge=1, le=365)
    numero_documento: str | None = Field(default=None, max_length=80)
    motivo: str = Field(max_length=700)
    descripcion: str | None = Field(default=None, max_length=1000)
    periodo_evaluacion_id: int | None = None


class JustificanteReviewRequest(BaseModel):
    estatus: str = Field(
        description="Nuevo estatus: APROBADO, RECHAZADO o CANCELADO."
    )
    dias_aprobados: int | None = Field(
        default=None,
        ge=0,
        description="Días aprobados. Obligatorio cuando estatus = APROBADO.",
    )
    comentario_revision: str | None = Field(
        default=None,
        max_length=1000,
    )


class JustificantesContadoresResponse(BaseModel):
    total: int = 0
    PENDIENTE: int = 0
    APROBADO: int = 0
    RECHAZADO: int = 0
    CANCELADO: int = 0
