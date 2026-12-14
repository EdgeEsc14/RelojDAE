"""
Generador del Formulario Oficial de Justificación de Incidencias del Personal.

Reproduce fielmente el formato DAE / IPN:
  - Encabezado institucional (logo + nombre + DAE)
  - Sección superior: formulario completo (8 tipos + firmas)
  - Sección inferior: talón (Nombre, Área, Días + firmas)
  - Pie: dirección institucional
  - Checkboxes estilo ( ) / (X)
  - Dos páginas: una por copia
"""

from __future__ import annotations

import io
from datetime import date, datetime
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import cm, mm
from reportlab.pdfgen import canvas as pdf_canvas

from app.services.institucion_config import (
    obtener_configuracion_institucional,
    obtener_logo_path,
)

# ============================================================
# Medidas base (carta = 612 × 792 pt)
# ============================================================
PAGE_W, PAGE_H = letter     # 612 × 792 pt
ML = 1.4 * cm
MR = 1.4 * cm
MT = 1.2 * cm
MB = 1.2 * cm
UW = PAGE_W - ML - MR      # ancho útil ≈ 18.6 cm

# ── Alturas de cada sección (ajustadas para llenar la hoja completa) ──
H_LOGO        = 2.0  * cm   # encabezado con logo
H_EMP_BOX     = 2.8  * cm   # caja datos empleado
H_TABLE_HDR   = 7    * mm   # cabecera de la tabla
H_ROW_STD     = 8.0  * mm   # fila estándar
H_ROW_NUM     = 10.0 * mm   # fila con campo No. Documento
H_SIG_HDR     = 7    * mm   # cabecera bloque de firmas
H_SIG_BODY    = 2.0  * cm   # cuerpo bloque de firmas
H_TALON       = 2.4  * cm   # caja datos talón
H_SEP         = 10   * mm   # separador entre formulario y talón

# ============================================================
# Colores institucionales
# ============================================================
C_GUINDA = colors.HexColor("#6b1f3c")
C_PINK   = colors.HexColor("#e8d4de")
C_BORDER = colors.HexColor("#999999")
C_BLACK  = colors.black
C_WHITE  = colors.white
C_MUTED  = colors.HexColor("#777777")

# ============================================================
# Tipos de incidencia en orden del formulario original
# ============================================================
TIPOS = [
    # (codigo, etiqueta, tiene_num_doc, _reservado)
    ("DIA_ECONOMICO",
     "DÍA(S) ECONÓMICO(S)",
     False, None),
    ("ENFERMEDAD",
     "POR ENFERMEDAD (ANEXAR INCAPACIDAD)",
     True,  None),
    ("CUIDADOS_FAMILIARES",
     "CUIDADOS MATERNOS O FAMILIARES (ANEXAR COMPROBANTE)",
     True,  None),
    ("RETARDO",
     "RETARDO(S)  (2 POR QUINCENA)",
     False, None),
    ("PERMISO_SALIDA",
     "PERMISO DE SALIR ANTES DE LA HORA",
     False, None),
    ("PERMISO_ENTRADA",
     "PERMISO DE ENTRAR DESPUÉS DE LA HORA",
     False, None),
    ("REPOSICION_TIEMPO",
     "REPOSICIÓN DE TIEMPO (ANEXAR OFICIO Y/O MEMORANDUM)",
     False, None),
    ("OTRO",
     "OTRO(S)",
     False, None),
]

NUM_DOC_ETIQUETA = {
    "ENFERMEDAD":         "No. DE INCAP.:",
    "CUIDADOS_FAMILIARES": "No. DE COMP.:",
}


# ============================================================
# Helpers
# ============================================================

def _s(v, fb: str = "") -> str:
    return str(v or "").strip() or fb


def _fecha(v) -> str:
    if v is None:
        return ""
    if isinstance(v, (date, datetime)):
        return v.strftime("%d/%m/%Y")
    return str(v)


def _hline(c: pdf_canvas.Canvas, x1, y, x2, lw: float = 0.4):
    c.setStrokeColor(C_BORDER)
    c.setLineWidth(lw)
    c.line(x1, y, x2, y)


def _vline(c: pdf_canvas.Canvas, x, y1, y2, lw: float = 0.4):
    c.setStrokeColor(C_BORDER)
    c.setLineWidth(lw)
    c.line(x, y1, x, y2)


def _rounded_rect(c: pdf_canvas.Canvas, x, y, w, h, r=3,
                  stroke=1, fill=0,
                  stroke_color=None, fill_color=None):
    if stroke_color:
        c.setStrokeColor(stroke_color)
    if fill_color:
        c.setFillColor(fill_color)
    c.roundRect(x, y, w, h, r, stroke=stroke, fill=fill)


# ============================================================
# Encabezado institucional
# ============================================================

def _draw_header(c: pdf_canvas.Canvas, x0, y_top, nombre_inst: str):
    logo_sz  = H_LOGO
    logo_path = obtener_logo_path()
    if logo_path and logo_path.exists():
        try:
            c.drawImage(str(logo_path), x0, y_top - logo_sz,
                        width=logo_sz, height=logo_sz,
                        preserveAspectRatio=True, mask="auto")
        except Exception:
            pass

    # Texto institucional centrado
    cx = x0 + UW / 2
    c.setFillColor(C_BLACK)
    c.setFont("Helvetica-Bold", 11)
    c.drawCentredString(cx, y_top - 5.5*mm, nombre_inst.upper())
    c.setFont("Helvetica", 7.5)
    c.drawCentredString(cx, y_top - 10*mm,  "SECRETARÍA DE SERVICIOS EDUCATIVOS")
    c.drawCentredString(cx, y_top - 13.5*mm, "DIRECCIÓN DE ADMINISTRACIÓN ESCOLAR")
    c.drawCentredString(cx, y_top - 17*mm,   "DEPARTAMENTO DE SERVICIOS ADMINISTRATIVOS")

    # Caja DAE (derecha)
    dae_w = 2.5 * cm
    dae_h = logo_sz
    dae_x = x0 + UW - dae_w
    _rounded_rect(c, dae_x, y_top - dae_h, dae_w, dae_h, r=4,
                  stroke=1, fill=0, stroke_color=C_BORDER)
    c.setFillColor(C_GUINDA)
    c.setFont("Helvetica-Bold", 18)
    c.drawCentredString(dae_x + dae_w / 2, y_top - dae_h * 0.46, "DAE")
    c.setFont("Helvetica", 5.5)
    c.setFillColor(C_BLACK)
    c.drawCentredString(dae_x + dae_w / 2, y_top - dae_h * 0.65, "Dirección de")
    c.drawCentredString(dae_x + dae_w / 2, y_top - dae_h * 0.80, "Administración Escolar")

    return y_top - logo_sz - 2*mm


# ============================================================
# Título del formulario
# ============================================================

def _draw_titulo(c: pdf_canvas.Canvas, x0, y_top):
    cx = x0 + UW / 2
    c.setFillColor(C_GUINDA)
    c.setFont("Helvetica-Bold", 10.5)
    c.drawCentredString(cx, y_top - 5.5*mm, "JUSTIFICACIÓN DE INCIDENCIAS DEL PERSONAL")
    return y_top - 11*mm


# ============================================================
# Bloque de datos del empleado
# ============================================================

def _draw_datos_empleado(c: pdf_canvas.Canvas, x0, y_top,
                          nombre, rfc, area, folio_txt, estatus):
    h      = H_EMP_BOX
    w_emp  = UW * 0.65
    w_box  = UW - w_emp - 3*mm

    # Caja izquierda
    _rounded_rect(c, x0, y_top - h, w_emp, h, r=4,
                  stroke=1, fill=0, stroke_color=C_BORDER)

    gap = h / 4
    ly  = y_top - gap * 0.9
    for lbl, val in [("NOMBRE:", nombre), ("R.F.C.", rfc), ("ÁREA DE ADSCRIPCIÓN:", area)]:
        c.setFillColor(C_BLACK)
        c.setFont("Helvetica-Bold", 7.5)
        lw = c.stringWidth(lbl, "Helvetica-Bold", 7.5)
        c.drawString(x0 + 3*mm, ly, lbl)
        c.setFont("Helvetica", 7.5)
        if val:
            c.drawString(x0 + 3*mm + lw + 2*mm, ly, val)
        _hline(c, x0 + 3*mm + lw + 1*mm, ly - 1.5*mm, x0 + w_emp - 3*mm)
        ly -= gap

    # Caja derecha (sello / folio)
    bx = x0 + w_emp + 3*mm
    _rounded_rect(c, bx, y_top - h, w_box, h, r=4,
                  stroke=1, fill=0, stroke_color=C_BORDER)
    if folio_txt:
        c.setFont("Helvetica", 5.5)
        c.setFillColor(C_MUTED)
        c.drawCentredString(bx + w_box / 2, y_top - h * 0.20, "FOLIO")
        c.setFont("Helvetica-Bold", 8)
        c.setFillColor(C_GUINDA)
        c.drawCentredString(bx + w_box / 2, y_top - h * 0.45, folio_txt)
        clr = {"APROBADO":  colors.HexColor("#15803d"),
               "RECHAZADO": colors.HexColor("#b91c1c")}.get(estatus, C_GUINDA)
        c.setFont("Helvetica-Bold", 7)
        c.setFillColor(clr)
        c.drawCentredString(bx + w_box / 2, y_top - h * 0.68, estatus)

    return y_top - h - 4*mm


# ============================================================
# Tabla de tipos de incidencia
# ============================================================

def _draw_tabla_tipos(c: pdf_canvas.Canvas, x0, y_top,
                       tipo_sel, num_doc, dias_sol, fecha_inc):
    h_hdr    = H_TABLE_HDR
    tabla_h  = h_hdr + sum(H_ROW_NUM if t[2] else H_ROW_STD for t in TIPOS)

    col_tipo  = UW * 0.70
    col_fecha = UW - col_tipo
    tabla_y0  = y_top - tabla_h

    # Borde exterior redondeado
    _rounded_rect(c, x0, tabla_y0, UW, tabla_h, r=4,
                  stroke=1, fill=0, stroke_color=C_BORDER)

    # ── Cabecera ──
    _rounded_rect(c, x0, y_top - h_hdr, UW, h_hdr, r=4,
                  stroke=0, fill=1, fill_color=C_PINK)
    c.setFillColor(C_BLACK)
    c.setFont("Helvetica-Bold", 8)
    c.drawCentredString(x0 + col_tipo / 2,             y_top - 4.8*mm, "TIPO DE INCIDENCIA")
    c.drawCentredString(x0 + col_tipo + col_fecha / 2,  y_top - 4.8*mm, "FECHA Y HORA")
    _vline(c, x0 + col_tipo, y_top - h_hdr, y_top)

    cur_y = y_top - h_hdr

    for codigo, etiqueta, tiene_num, _ in TIPOS:
        h_row      = H_ROW_NUM if tiene_num else H_ROW_STD
        row_bottom = cur_y - h_row
        sel        = (tipo_sel == codigo)

        # Fondo suave si está seleccionado
        if sel:
            c.setFillColor(colors.HexColor("#f5ecf0"))
            c.rect(x0, row_bottom, UW, h_row, stroke=0, fill=1)

        # Separadores
        _hline(c, x0, cur_y, x0 + UW)
        _vline(c, x0 + col_tipo, row_bottom, cur_y)

        # ── Columna izquierda ──
        mid_y = row_bottom + h_row / 2 - 1.5*mm

        c.setFillColor(C_BLACK)
        font_txt = "Helvetica-Bold" if sel else "Helvetica"

        if codigo == "OTRO":
            c.setFont(font_txt, 7)
            lbl_w = c.stringWidth("OTRO(S) ", font_txt, 7)
            c.drawString(x0 + 3*mm, mid_y, "OTRO(S)")
            _hline(c, x0 + 3*mm + lbl_w, mid_y - 1*mm, x0 + col_tipo - 10*mm)
        else:
            c.setFont(font_txt, 7)
            c.drawString(x0 + 3*mm, mid_y, etiqueta)

        # Checkbox
        cb_x = x0 + col_tipo - 8.5*mm
        c.setFont("Helvetica-Bold" if sel else "Helvetica", 8.5)
        c.setFillColor(C_GUINDA if sel else C_BLACK)
        c.drawCentredString(cb_x + 3*mm, mid_y, "(X)" if sel else "( )")

        # ── Columna derecha ──
        rx  = x0 + col_tipo + 3*mm
        rw  = col_fecha - 6*mm
        rr  = rx + rw
        # posición vertical: líneas en la parte baja de la celda
        line_y_1 = row_bottom + h_row * 0.60   # línea superior (si hay 2)
        line_y_2 = row_bottom + 2.5*mm          # línea inferior / única

        if sel:
            if tiene_num and num_doc:
                lbl_num = NUM_DOC_ETIQUETA.get(codigo, "No.:")
                c.setFont("Helvetica-Bold", 6.8)
                c.setFillColor(C_BLACK)
                c.drawString(rx, line_y_1, f"{lbl_num} {num_doc}")
                c.setFont("Helvetica", 6.8)
                c.drawString(rx, line_y_2, f"DÍA(S): {dias_sol}    {fecha_inc}")
            elif tiene_num:
                lbl_num = NUM_DOC_ETIQUETA.get(codigo, "No.:")
                c.setFont("Helvetica", 6.5)
                c.setFillColor(C_BLACK)
                tw = c.stringWidth(lbl_num + " ", "Helvetica", 6.5)
                c.drawString(rx, line_y_1, lbl_num)
                _hline(c, rx + tw, line_y_1 - 1.5*mm, rr - 18*mm)
                dw = c.stringWidth("DÍA(S) ", "Helvetica", 6.5)
                c.drawString(rr - 18*mm, line_y_1, "DÍA(S)")
                _hline(c, rr - 18*mm + dw, line_y_1 - 1.5*mm, rr)
                _hline(c, rx, line_y_2 - 1.5*mm, rr)
            else:
                c.setFont("Helvetica", 6.8)
                c.setFillColor(C_BLACK)
                c.drawString(rx, line_y_2, f"DÍA(S): {dias_sol}    {fecha_inc}")
        else:
            if tiene_num:
                lbl_num = NUM_DOC_ETIQUETA.get(codigo, "No.:")
                c.setFont("Helvetica", 6.5)
                c.setFillColor(C_BLACK)
                tw = c.stringWidth(lbl_num + " ", "Helvetica", 6.5)
                c.drawString(rx, line_y_1, lbl_num)
                _hline(c, rx + tw, line_y_1 - 1.5*mm, rr - 18*mm)
                dw = c.stringWidth("  DÍA(S) ", "Helvetica", 6.5)
                c.drawString(rr - 18*mm, line_y_1, "DÍA(S)")
                _hline(c, rr - 18*mm + dw, line_y_1 - 1.5*mm, rr)
            else:
                # Línea simple de fecha/hora
                _hline(c, rx, line_y_2 - 1*mm, rr)

        cur_y -= h_row

    return tabla_y0 - 4*mm


# ============================================================
# Bloque de firmas (4 columnas)
# ============================================================

def _draw_firmas(c: pdf_canvas.Canvas, x0, y_top):
    h_hdr   = H_SIG_HDR
    h_body  = H_SIG_BODY
    total_h = h_hdr + h_body
    cw      = UW / 4

    sig_cols = [
        ("SOLICITA",       "",                       "NOMBRE Y FIRMA"),
        ("AUTORIZA",       "JEFE DEL DEPARTAMENTO",  "NOMBRE Y FIRMA"),
        ("Vo. Bo.",        "JEFE DE DIVISIÓN",        "NOMBRE Y FIRMA"),
        ("ADMINISTRATIVO", "",                        "NOMBRE Y FIRMA"),
    ]

    # Borde exterior
    _rounded_rect(c, x0, y_top - total_h, UW, total_h, r=4,
                  stroke=1, fill=0, stroke_color=C_BORDER)

    for i, (titulo, sub1, sub2) in enumerate(sig_cols):
        cx_col = x0 + i * cw

        # Cabecera con fondo rosa
        if i == 0:
            _rounded_rect(c, cx_col, y_top - h_hdr, cw, h_hdr, r=4,
                          stroke=0, fill=1, fill_color=C_PINK)
        elif i == 3:
            _rounded_rect(c, cx_col, y_top - h_hdr, cw, h_hdr, r=4,
                          stroke=0, fill=1, fill_color=C_PINK)
        else:
            c.setFillColor(C_PINK)
            c.rect(cx_col, y_top - h_hdr, cw, h_hdr, stroke=0, fill=1)

        c.setFillColor(C_BLACK)
        c.setFont("Helvetica-Bold", 7.5)
        c.drawCentredString(cx_col + cw / 2, y_top - 4.5*mm, titulo)

        if i < 3:
            _vline(c, cx_col + cw, y_top - total_h, y_top - h_hdr)
            _vline(c, cx_col + cw, y_top - h_hdr, y_top)

        # Texto pie de columna
        base_y = y_top - total_h + 9*mm
        c.setFont("Helvetica", 6.5)
        c.setFillColor(C_BLACK)
        if sub1:
            c.drawCentredString(cx_col + cw / 2, base_y,          sub1)
            c.drawCentredString(cx_col + cw / 2, base_y - 4.5*mm, sub2)
        else:
            c.drawCentredString(cx_col + cw / 2, base_y, sub2)

    return y_top - total_h - 2*mm


# ============================================================
# Talón inferior
# ============================================================

def _draw_talon(c: pdf_canvas.Canvas, x0, y_top, nombre, area, dias_sol):
    h      = H_TALON
    w_emp  = UW * 0.65
    w_box  = UW - w_emp - 3*mm

    # Caja izquierda
    _rounded_rect(c, x0, y_top - h, w_emp, h, r=4,
                  stroke=1, fill=0, stroke_color=C_BORDER)

    gap = h / 3.5
    ly  = y_top - gap * 0.85
    for lbl, val in [("NOMBRE:", nombre),
                     ("ÁREA DE ADSCRIPCIÓN:", area),
                     ("DÍAS A JUSTIFICAR:", dias_sol)]:
        c.setFillColor(C_BLACK)
        c.setFont("Helvetica-Bold", 7.5)
        lw = c.stringWidth(lbl, "Helvetica-Bold", 7.5)
        c.drawString(x0 + 3*mm, ly, lbl)
        c.setFont("Helvetica", 7.5)
        if val:
            c.drawString(x0 + 3*mm + lw + 2*mm, ly, val)
        _hline(c, x0 + 3*mm + lw + 1*mm, ly - 1.5*mm, x0 + w_emp - 3*mm)
        ly -= gap

    # Caja derecha vacía
    bx = x0 + w_emp + 3*mm
    _rounded_rect(c, bx, y_top - h, w_box, h, r=4,
                  stroke=1, fill=0, stroke_color=C_BORDER)

    cur_y = y_top - h - 4*mm
    cur_y = _draw_firmas(c, x0, cur_y)
    return cur_y


# ============================================================
# Pie de página
# ============================================================

def _draw_pie(c: pdf_canvas.Canvas, pie: str):
    if not pie:
        pie = ('Unidad Profesional "Adolfo López Mateos", Av. Instituto Politécnico Nacional '
               'No. 1936, Col. Lindavista, Ciudad de México C.P. 07738 '
               'Tel.55 5729-6000, Exts. 54002 y 54036, www.dae.ipn.mx')
    c.setFont("Helvetica", 6)
    c.setFillColor(C_MUTED)
    c.drawCentredString(PAGE_W / 2, MB + 3*mm, pie)


# ============================================================
# Separador punteado entre formulario y talón
# ============================================================

def _draw_separator(c: pdf_canvas.Canvas, x0, y):
    c.setStrokeColor(C_BORDER)
    c.setLineWidth(0.5)
    c.setDash([3, 3], 0)
    c.line(x0, y, x0 + UW, y)
    c.setDash([], 0)


# ============================================================
# Página completa del formulario
# ============================================================

def _draw_formulario(c: pdf_canvas.Canvas, datos: dict, config: dict):
    j   = datos.get("justificante", {})
    emp = datos.get("empleado", {})

    nombre_inst = _s(config.get("nombre_institucion"), "Institución")
    pie         = _s(config.get("pie_pagina"))

    tipo_codigo = _s(j.get("tipo_justificante_codigo"))
    num_doc     = _s(j.get("numero_documento"))
    dias_sol    = _s(j.get("dias_solicitados"), "1")
    fecha_inc   = _fecha(j.get("fecha_incidencia"))
    estatus     = _s(j.get("estatus"), "PENDIENTE")
    folio       = _s(j.get("folio")) or (f"ID-{j['id']}" if j.get("id") else "")

    nombre_emp  = _s(emp.get("nombre_completo"), "—")
    rfc         = _s(emp.get("rfc"))
    area        = _s(emp.get("departamento"), _s(emp.get("unidad_organizacional")))

    x0    = ML
    cur_y = PAGE_H - MT

    # 1. Encabezado
    cur_y = _draw_header(c, x0, cur_y, nombre_inst)
    cur_y -= 2*mm

    # 2. Título
    cur_y = _draw_titulo(c, x0, cur_y)
    cur_y -= 3*mm

    # 3. Datos empleado
    cur_y = _draw_datos_empleado(c, x0, cur_y, nombre_emp, rfc, area, folio, estatus)

    # 4. Tabla de tipos
    cur_y = _draw_tabla_tipos(c, x0, cur_y, tipo_codigo, num_doc, dias_sol, fecha_inc)

    # 5. Firmas (sección superior)
    cur_y = _draw_firmas(c, x0, cur_y)

    # 6. Separador
    cur_y -= H_SEP / 2
    _draw_separator(c, x0, cur_y)
    cur_y -= H_SEP / 2

    # 7. Talón inferior
    cur_y = _draw_talon(c, x0, cur_y, nombre_emp, area, dias_sol)

    # 8. Pie de página
    _draw_pie(c, pie)


# ============================================================
# Función pública
# ============================================================

def generar_justificante_pdf(datos: dict[str, Any]) -> bytes:
    """
    Genera el formulario en 2 páginas carta (una copia por página).
    """
    buffer = io.BytesIO()
    c = pdf_canvas.Canvas(buffer, pagesize=letter)
    c.setTitle("Justificación de Incidencias del Personal")
    c.setAuthor("RelojDAE — Sistema de Control de Asistencia")

    config = obtener_configuracion_institucional()

    _draw_formulario(c, datos, config)
    c.showPage()

    _draw_formulario(c, datos, config)
    c.showPage()

    c.save()
    return buffer.getvalue()
