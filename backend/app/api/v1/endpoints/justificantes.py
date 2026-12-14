"""
Endpoints para gestión de justificantes.

CRUD con control de acceso por módulo INCIDENCIAS.
"""

from __future__ import annotations

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.access_control import AccessScope
from app.core.auth_dependencies import get_current_user, require_module_access
from app.core.database import get_db
from app.repositories.justificantes_repo import (
    contar_justificantes_por_estatus,
    crear_justificante,
    listar_justificantes,
    obtener_justificante_por_id,
    obtener_datos_pdf_justificante,
    revisar_justificante,
)
from app.services.justificante_pdf_service import generar_justificante_pdf
from app.schemas.justificantes import (
    JustificanteCreateRequest,
    JustificanteDetailResponse,
    JustificanteListItem,
    JustificanteReviewRequest,
    JustificantesContadoresResponse,
)


router = APIRouter(
    prefix="/justificantes",
    tags=["Justificantes"],
)


# ============================================================
# GET /justificantes
# ============================================================


@router.get("", response_model=dict)
def get_justificantes(
    db: Annotated[Session, Depends(get_db)],
    access_scope: Annotated[
        AccessScope,
        Depends(require_module_access("INCIDENCIAS", "consultar")),
    ],
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    estatus: str | None = Query(default=None),
    tipo_justificante_id: int | None = Query(default=None),
    empleado_id: int | None = Query(default=None),
    fecha_inicio: date | None = Query(default=None),
    fecha_fin: date | None = Query(default=None),
    busqueda: str | None = Query(default=None, max_length=100),
) -> dict:
    return listar_justificantes(
        db,
        access_scope,
        page=page,
        page_size=page_size,
        estatus=estatus,
        tipo_justificante_id=tipo_justificante_id,
        empleado_id=empleado_id,
        fecha_inicio=fecha_inicio,
        fecha_fin=fecha_fin,
        busqueda=busqueda,
    )


# ============================================================
# GET /justificantes/contadores
# ============================================================


@router.get("/contadores", response_model=JustificantesContadoresResponse)
def get_contadores(
    db: Annotated[Session, Depends(get_db)],
    access_scope: Annotated[
        AccessScope,
        Depends(require_module_access("INCIDENCIAS", "consultar")),
    ],
) -> dict:
    return contar_justificantes_por_estatus(db, access_scope)


# ============================================================
# GET /justificantes/{id}
# ============================================================


@router.get("/{justificante_id}", response_model=JustificanteDetailResponse)
def get_justificante(
    justificante_id: int,
    db: Annotated[Session, Depends(get_db)],
    access_scope: Annotated[
        AccessScope,
        Depends(require_module_access("INCIDENCIAS", "consultar")),
    ],
) -> dict:
    justificante = obtener_justificante_por_id(db, justificante_id, access_scope)

    if justificante is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No existe justificante con id {justificante_id} o no tienes acceso.",
        )

    return justificante


# ============================================================
# POST /justificantes
# ============================================================


@router.post("", status_code=status.HTTP_201_CREATED)
def post_crear_justificante(
    payload: JustificanteCreateRequest,
    db: Annotated[Session, Depends(get_db)],
    access_scope: Annotated[
        AccessScope,
        Depends(require_module_access("INCIDENCIAS", "crear")),
    ],
    current_user: Annotated[dict, Depends(get_current_user)],
) -> dict:
    if access_scope.data_scope == "PROPIO":
        if (
            access_scope.employee_id is None
            or payload.empleado_id != access_scope.employee_id
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Solo puedes registrar justificantes para tu propio perfil.",
            )

    try:
        result = crear_justificante(
            db,
            empleado_id=payload.empleado_id,
            tipo_justificante_id=payload.tipo_justificante_id,
            fecha_incidencia=payload.fecha_incidencia,
            dias_solicitados=payload.dias_solicitados,
            motivo=payload.motivo,
            descripcion=payload.descripcion,
            numero_documento=payload.numero_documento,
            periodo_evaluacion_id=payload.periodo_evaluacion_id,
            solicitado_por_usuario_id=current_user["id"],
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    return result


# ============================================================
# GET /justificantes/{id}/pdf — Formulario en PDF
# ============================================================


@router.get("/{justificante_id}/pdf")
def get_justificante_pdf(
    justificante_id: int,
    db: Annotated[Session, Depends(get_db)],
    access_scope: Annotated[
        AccessScope,
        Depends(require_module_access("INCIDENCIAS", "consultar")),
    ],
) -> Response:
    datos = obtener_datos_pdf_justificante(db, justificante_id, access_scope)

    if datos is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No existe justificante con id {justificante_id} o no tienes acceso.",
        )

    try:
        pdf_bytes = generar_justificante_pdf(datos)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al generar el PDF del justificante.",
        ) from exc

    folio = datos.get("justificante", {}).get("folio") or str(justificante_id)
    filename = f"justificante_{folio}.pdf"

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'inline; filename="{filename}"',
        },
    )


# ============================================================
# PATCH /justificantes/{id}/revisar
# ============================================================


@router.patch("/{justificante_id}/revisar")
def patch_revisar_justificante(
    justificante_id: int,
    payload: JustificanteReviewRequest,
    db: Annotated[Session, Depends(get_db)],
    _access_scope: Annotated[
        AccessScope,
        Depends(require_module_access("INCIDENCIAS", "aprobar")),
    ],
    current_user: Annotated[dict, Depends(get_current_user)],
) -> dict:
    try:
        result = revisar_justificante(
            db,
            justificante_id,
            estatus=payload.estatus,
            dias_aprobados=payload.dias_aprobados,
            comentario_revision=payload.comentario_revision,
            revisado_por_usuario_id=current_user["id"],
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No existe justificante con id {justificante_id}.",
        )

    return result
