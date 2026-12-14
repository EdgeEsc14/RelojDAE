"""
Repositorio para gestión de justificantes.

Accede a asistencia.justificantes, asistencia.tipos_justificante
y tablas relacionadas.
"""

from __future__ import annotations

from datetime import date, datetime, timezone

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.access_control import AccessScope


ACCESS_SCOPE_SQL = """
(
    :access_data_scope = 'TOTAL'

    OR (
        :access_data_scope = 'PROPIO'
        AND e.id = :access_employee_id
    )

    OR (
        :access_data_scope = 'AREA'
        AND e.unidad_organizacional_id = ANY(
            CAST(:access_unit_ids AS BIGINT[])
        )
    )
)
"""


def _access_params(access_scope: AccessScope) -> dict:
    return {
        "access_data_scope": access_scope.data_scope,
        "access_employee_id": access_scope.employee_id,
        "access_unit_ids": list(access_scope.allowed_unit_ids),
    }


# ============================================================
# Listar justificantes
# ============================================================


def listar_justificantes(
    db: Session,
    access_scope: AccessScope,
    *,
    page: int = 1,
    page_size: int = 20,
    estatus: str | None = None,
    tipo_justificante_id: int | None = None,
    empleado_id: int | None = None,
    fecha_inicio: date | None = None,
    fecha_fin: date | None = None,
    busqueda: str | None = None,
) -> dict:
    filtros = [f"AND {ACCESS_SCOPE_SQL}"]
    params: dict = _access_params(access_scope)

    if estatus:
        filtros.append("AND j.estatus = :estatus")
        params["estatus"] = estatus

    if tipo_justificante_id:
        filtros.append("AND j.tipo_justificante_id = :tipo_justificante_id")
        params["tipo_justificante_id"] = tipo_justificante_id

    if empleado_id:
        filtros.append("AND e.id = :empleado_id")
        params["empleado_id"] = empleado_id

    if fecha_inicio:
        filtros.append("AND j.fecha_incidencia >= :fecha_inicio")
        params["fecha_inicio"] = fecha_inicio

    if fecha_fin:
        filtros.append("AND j.fecha_incidencia <= :fecha_fin")
        params["fecha_fin"] = fecha_fin

    if busqueda:
        filtros.append(
            """
            AND (
                e.nombre_completo ILIKE :busqueda
                OR e.codigo_empleado ILIKE :busqueda
                OR j.motivo ILIKE :busqueda
                OR tj.nombre ILIKE :busqueda
            )
            """
        )
        params["busqueda"] = f"%{busqueda}%"

    where_extra = " ".join(filtros)

    count_sql = f"""
        SELECT COUNT(*) AS total
        FROM asistencia.justificantes j
        JOIN personal.empleados e ON e.id = j.empleado_id
        LEFT JOIN asistencia.tipos_justificante tj ON tj.id = j.tipo_justificante_id
        LEFT JOIN organizacion.unidades_organizacionales uo ON uo.id = e.unidad_organizacional_id
        WHERE 1=1
        {where_extra}
    """

    total = db.execute(text(count_sql), params).scalar() or 0

    offset = (page - 1) * page_size
    params["limit"] = page_size
    params["offset"] = offset

    list_sql = f"""
        SELECT
            j.id,
            j.empleado_id,
            e.codigo_empleado,
            e.nombre_completo                   AS nombre_empleado,
            uo.nombre                           AS departamento,
            j.tipo_justificante_id,
            tj.codigo                           AS tipo_justificante_codigo,
            tj.nombre                           AS tipo_justificante_nombre,
            j.folio,
            j.motivo,
            j.fecha_incidencia,
            j.numero_documento,
            j.dias_solicitados,
            j.dias_aprobados,
            j.estatus,
            j.fecha_solicitud,
            j.fecha_revision
        FROM asistencia.justificantes j
        JOIN personal.empleados e ON e.id = j.empleado_id
        LEFT JOIN asistencia.tipos_justificante tj ON tj.id = j.tipo_justificante_id
        LEFT JOIN organizacion.unidades_organizacionales uo ON uo.id = e.unidad_organizacional_id
        WHERE 1=1
        {where_extra}
        ORDER BY j.fecha_solicitud DESC
        LIMIT :limit OFFSET :offset
    """

    rows = db.execute(text(list_sql), params).mappings().all()

    return {
        "items": [dict(r) for r in rows],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


# ============================================================
# Contadores por estatus
# ============================================================


def contar_justificantes_por_estatus(
    db: Session,
    access_scope: AccessScope,
) -> dict:
    params = _access_params(access_scope)

    sql = f"""
        SELECT j.estatus, COUNT(*) AS cantidad
        FROM asistencia.justificantes j
        JOIN personal.empleados e ON e.id = j.empleado_id
        LEFT JOIN organizacion.unidades_organizacionales uo ON uo.id = e.unidad_organizacional_id
        WHERE {ACCESS_SCOPE_SQL}
        GROUP BY j.estatus
    """

    rows = db.execute(text(sql), params).mappings().all()

    result: dict = {
        "total": 0,
        "PENDIENTE": 0,
        "APROBADO": 0,
        "RECHAZADO": 0,
        "CANCELADO": 0,
    }
    for row in rows:
        estatus = row["estatus"]
        cantidad = int(row["cantidad"])
        result["total"] += cantidad
        if estatus in result:
            result[estatus] = cantidad

    return result


# ============================================================
# Obtener por ID
# ============================================================


def obtener_justificante_por_id(
    db: Session,
    justificante_id: int,
    access_scope: AccessScope,
) -> dict | None:
    params = _access_params(access_scope)
    params["justificante_id"] = justificante_id

    sql = f"""
        SELECT
            j.id,
            j.empleado_id,
            e.codigo_empleado,
            e.nombre_completo                   AS nombre_empleado,
            uo.nombre                           AS departamento,
            j.tipo_justificante_id,
            tj.codigo                           AS tipo_justificante_codigo,
            tj.nombre                           AS tipo_justificante_nombre,
            tj.requiere_documento,
            tj.requiere_numero_documento,
            tj.etiqueta_numero_documento,
            j.folio,
            j.motivo,
            j.descripcion,
            j.fecha_incidencia,
            j.numero_documento,
            j.dias_solicitados,
            j.dias_aprobados,
            j.puntos_solicitados,
            j.puntos_aprobados,
            j.documento_url,
            j.estatus,
            j.solicitado_por_usuario_id,
            j.revisado_por_usuario_id,
            j.fecha_solicitud,
            j.fecha_revision,
            j.comentario_revision,
            j.fecha_creacion,
            j.fecha_modificacion
        FROM asistencia.justificantes j
        JOIN personal.empleados e ON e.id = j.empleado_id
        LEFT JOIN asistencia.tipos_justificante tj ON tj.id = j.tipo_justificante_id
        LEFT JOIN organizacion.unidades_organizacionales uo ON uo.id = e.unidad_organizacional_id
        WHERE j.id = :justificante_id
        AND {ACCESS_SCOPE_SQL}
    """

    row = db.execute(text(sql), params).mappings().first()
    if row is None:
        return None
    result = dict(row)
    result.setdefault("requiere_documento", False)
    result.setdefault("requiere_numero_documento", False)
    return result


# ============================================================
# Datos para PDF
# ============================================================


def obtener_datos_pdf_justificante(
    db: Session,
    justificante_id: int,
    access_scope: AccessScope,
) -> dict | None:
    params = _access_params(access_scope)
    params["justificante_id"] = justificante_id

    sql = f"""
        SELECT
            j.id,
            j.folio,
            j.motivo,
            j.descripcion,
            j.fecha_incidencia,
            j.numero_documento,
            j.dias_solicitados,
            j.dias_aprobados,
            j.estatus,
            j.fecha_solicitud,
            j.fecha_revision,
            j.comentario_revision,
            tj.codigo                           AS tipo_justificante_codigo,
            tj.nombre                           AS tipo_justificante_nombre,
            tj.etiqueta_numero_documento,
            e.id                                AS empleado_id,
            e.nombre_completo,
            e.codigo_empleado,
            e.rfc,
            uo.nombre                           AS departamento
        FROM asistencia.justificantes j
        JOIN personal.empleados e ON e.id = j.empleado_id
        LEFT JOIN asistencia.tipos_justificante tj ON tj.id = j.tipo_justificante_id
        LEFT JOIN organizacion.unidades_organizacionales uo ON uo.id = e.unidad_organizacional_id
        WHERE j.id = :justificante_id
        AND {ACCESS_SCOPE_SQL}
    """

    row = db.execute(text(sql), params).mappings().first()
    if row is None:
        return None

    r = dict(row)
    return {
        "justificante": {
            "id": r["id"],
            "folio": r["folio"],
            "motivo": r["motivo"],
            "descripcion": r["descripcion"],
            "fecha_incidencia": r["fecha_incidencia"],
            "numero_documento": r["numero_documento"],
            "dias_solicitados": r["dias_solicitados"],
            "dias_aprobados": r["dias_aprobados"],
            "estatus": r["estatus"],
            "fecha_solicitud": r["fecha_solicitud"],
            "fecha_revision": r["fecha_revision"],
            "comentario_revision": r["comentario_revision"],
            "tipo_justificante_codigo": r["tipo_justificante_codigo"],
            "tipo_justificante_nombre": r["tipo_justificante_nombre"],
            "etiqueta_numero_documento": r["etiqueta_numero_documento"],
        },
        "empleado": {
            "id": r["empleado_id"],
            "nombre_completo": r["nombre_completo"],
            "codigo_empleado": r["codigo_empleado"],
            "rfc": r["rfc"],
            "departamento": r["departamento"],
        },
    }


# ============================================================
# Crear justificante
# ============================================================


def crear_justificante(
    db: Session,
    *,
    empleado_id: int,
    tipo_justificante_id: int,
    fecha_incidencia: date,
    dias_solicitados: int,
    motivo: str,
    descripcion: str | None = None,
    numero_documento: str | None = None,
    periodo_evaluacion_id: int | None = None,
    solicitado_por_usuario_id: int | None = None,
) -> dict:
    tipo_row = db.execute(
        text(
            "SELECT id, nombre, requiere_numero_documento "
            "FROM asistencia.tipos_justificante WHERE id = :id AND activo = TRUE"
        ),
        {"id": tipo_justificante_id},
    ).mappings().first()

    if tipo_row is None:
        raise ValueError(
            f"No existe un tipo de justificante activo con id {tipo_justificante_id}."
        )

    if tipo_row["requiere_numero_documento"] and not numero_documento:
        raise ValueError(
            f"El tipo '{tipo_row['nombre']}' requiere número de documento."
        )

    # Buscar el periodo vigente si no se proporciona
    if periodo_evaluacion_id is None:
        per_row = db.execute(
            text(
                """
                SELECT id FROM asistencia.periodos_evaluacion
                WHERE :fecha BETWEEN fecha_inicio AND fecha_fin
                AND activo = TRUE
                ORDER BY fecha_inicio DESC
                LIMIT 1
                """
            ),
            {"fecha": fecha_incidencia},
        ).scalar()
        if per_row is None:
            raise ValueError(
                f"No existe un período de evaluación activo para la fecha {fecha_incidencia}."
            )
        periodo_evaluacion_id = per_row

    insert_sql = """
        INSERT INTO asistencia.justificantes (
            empleado_id,
            periodo_evaluacion_id,
            tipo_justificante_id,
            motivo,
            descripcion,
            fecha_incidencia,
            numero_documento,
            dias_solicitados,
            solicitado_por_usuario_id,
            estatus
        )
        VALUES (
            :empleado_id,
            :periodo_evaluacion_id,
            :tipo_justificante_id,
            :motivo,
            :descripcion,
            :fecha_incidencia,
            :numero_documento,
            :dias_solicitados,
            :solicitado_por_usuario_id,
            'PENDIENTE'
        )
        RETURNING id
    """

    result = db.execute(
        text(insert_sql),
        {
            "empleado_id": empleado_id,
            "periodo_evaluacion_id": periodo_evaluacion_id,
            "tipo_justificante_id": tipo_justificante_id,
            "motivo": motivo,
            "descripcion": descripcion,
            "fecha_incidencia": fecha_incidencia,
            "numero_documento": numero_documento,
            "dias_solicitados": dias_solicitados,
            "solicitado_por_usuario_id": solicitado_por_usuario_id,
        },
    )
    new_id = result.scalar()
    db.commit()

    row = db.execute(
        text(
            """
            SELECT j.id, j.empleado_id, e.codigo_empleado,
                   e.nombre_completo AS nombre_empleado,
                   j.tipo_justificante_id, tj.nombre AS tipo_justificante_nombre,
                   j.motivo, j.fecha_incidencia, j.dias_solicitados, j.estatus,
                   j.fecha_solicitud
            FROM asistencia.justificantes j
            JOIN personal.empleados e ON e.id = j.empleado_id
            LEFT JOIN asistencia.tipos_justificante tj ON tj.id = j.tipo_justificante_id
            WHERE j.id = :id
            """
        ),
        {"id": new_id},
    ).mappings().first()

    return dict(row)


# ============================================================
# Revisar justificante (aprobar / rechazar / cancelar)
# ============================================================


def revisar_justificante(
    db: Session,
    justificante_id: int,
    *,
    estatus: str,
    dias_aprobados: int | None = None,
    comentario_revision: str | None = None,
    revisado_por_usuario_id: int | None = None,
) -> dict | None:
    estados_validos = {"APROBADO", "RECHAZADO", "CANCELADO"}
    if estatus not in estados_validos:
        raise ValueError(
            f"Estatus inválido '{estatus}'. Debe ser uno de: {', '.join(sorted(estados_validos))}."
        )

    actual = db.execute(
        text(
            "SELECT estatus, dias_solicitados FROM asistencia.justificantes WHERE id = :id"
        ),
        {"id": justificante_id},
    ).mappings().first()

    if actual is None:
        return None

    if actual["estatus"] != "PENDIENTE":
        raise ValueError(
            f"Solo se pueden revisar justificantes en estatus PENDIENTE. "
            f"Estatus actual: {actual['estatus']}."
        )

    if estatus == "APROBADO":
        if dias_aprobados is None:
            dias_aprobados = actual["dias_solicitados"]
        if dias_aprobados > actual["dias_solicitados"]:
            raise ValueError(
                "Los días aprobados no pueden exceder los días solicitados."
            )

    update_sql = """
        UPDATE asistencia.justificantes
        SET
            estatus                 = :estatus,
            dias_aprobados          = COALESCE(:dias_aprobados, dias_aprobados),
            revisado_por_usuario_id = :revisado_por,
            fecha_revision          = :fecha_revision,
            comentario_revision     = :comentario,
            fecha_modificacion      = CURRENT_TIMESTAMP
        WHERE id = :id
    """

    db.execute(
        text(update_sql),
        {
            "estatus": estatus,
            "dias_aprobados": dias_aprobados if estatus == "APROBADO" else None,
            "revisado_por": revisado_por_usuario_id,
            "fecha_revision": datetime.now(tz=timezone.utc),
            "comentario": comentario_revision,
            "id": justificante_id,
        },
    )
    db.commit()

    row = db.execute(
        text(
            """
            SELECT j.id, j.empleado_id, e.codigo_empleado,
                   e.nombre_completo AS nombre_empleado,
                   j.estatus, j.dias_solicitados, j.dias_aprobados,
                   j.comentario_revision, j.fecha_revision
            FROM asistencia.justificantes j
            JOIN personal.empleados e ON e.id = j.empleado_id
            WHERE j.id = :id
            """
        ),
        {"id": justificante_id},
    ).mappings().first()

    return dict(row)
