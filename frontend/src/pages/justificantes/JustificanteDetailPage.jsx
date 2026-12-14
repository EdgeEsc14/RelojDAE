import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  ArrowLeft,
  Calendar,
  CheckCircle2,
  Download,
  FileText,
  Hash,
  Loader,
  User,
  XCircle,
} from "lucide-react";

import PageHeader from "../../components/layout/PageHeader";
import {
  descargarJustificantePdf,
  getJustificante,
  revisarJustificante,
} from "../../api/justificantesApi";
import { useAuth } from "../../context/AuthContext";
import { getModulePermissions } from "../../utils/permissions";
import { MODULES } from "../../constants/permissions";

function formatDate(value) {
  if (!value) return "—";
  try {
    return new Date(value + "T00:00:00").toLocaleDateString("es-MX", {
      day: "2-digit", month: "long", year: "numeric",
    });
  } catch { return value; }
}

function formatDateTime(value) {
  if (!value) return "—";
  try {
    return new Intl.DateTimeFormat("es-MX", {
      dateStyle: "medium", timeStyle: "short",
    }).format(new Date(value));
  } catch { return value; }
}

function statusClass(s) {
  const v = (s || "").toUpperCase();
  if (v === "PENDIENTE") return "badge warning";
  if (v === "APROBADO")  return "badge success";
  if (v === "RECHAZADO") return "badge danger";
  return "badge neutral";
}

function statusLabel(s) {
  return {
    PENDIENTE: "Pendiente",
    APROBADO: "Aprobado",
    RECHAZADO: "Rechazado",
    CANCELADO: "Cancelado",
  }[(s || "").toUpperCase()] || s || "";
}

function InfoRow({ icon: Icon, label, value }) {
  if (!value && value !== 0) return null;
  return (
    <div
      style={{
        display: "flex", alignItems: "flex-start", gap: "12px",
        padding: "14px 0",
        borderBottom: "1px solid var(--color-border-soft)",
      }}
    >
      <div
        style={{
          width: "36px", height: "36px", borderRadius: "10px",
          background: "var(--color-primary-soft)",
          display: "grid", placeItems: "center",
          flexShrink: 0,
        }}
      >
        <Icon size={18} style={{ color: "var(--color-primary)" }} />
      </div>
      <div>
        <div style={{ fontSize: "11px", fontWeight: 700, color: "var(--color-text-muted)", letterSpacing: "0.06em", textTransform: "uppercase" }}>
          {label}
        </div>
        <div style={{ fontSize: "15px", fontWeight: 500, marginTop: "2px" }}>{value}</div>
      </div>
    </div>
  );
}

export default function JustificanteDetailPage() {
  const { justificanteId } = useParams();
  const { user }           = useAuth();
  const navigate           = useNavigate();
  const perms              = getModulePermissions(user?.role, MODULES.INCIDENCIAS);

  const [detalle,     setDetalle]     = useState(null);
  const [loading,     setLoading]     = useState(true);
  const [loadError,   setLoadError]   = useState("");

  const [revEstatus,    setRevEstatus]    = useState("");
  const [revDias,       setRevDias]       = useState("");
  const [revComentario, setRevComentario] = useState("");
  const [revLoading,    setRevLoading]    = useState(false);
  const [revError,      setRevError]      = useState("");
  const [revSuccess,    setRevSuccess]    = useState(false);

  const [pdfLoading, setPdfLoading] = useState(false);
  const [pdfError,   setPdfError]   = useState("");

  useEffect(() => {
    async function load() {
      setLoading(true); setLoadError("");
      try {
        const data = await getJustificante(justificanteId);
        setDetalle(data);
        setRevDias(String(data.dias_solicitados));
      } catch (err) {
        setLoadError(err.message || "Error al cargar el justificante.");
      } finally {
        setLoading(false);
      }
    }
    load();
  }, [justificanteId]);

  async function handleDescargarPdf() {
    setPdfLoading(true); setPdfError("");
    try {
      await descargarJustificantePdf(justificanteId);
    } catch (err) {
      setPdfError(err.message || "Error al generar el PDF.");
    } finally {
      setPdfLoading(false);
    }
  }

  async function handleRevisar(e) {
    e.preventDefault();
    if (!revEstatus) { setRevError("Selecciona una decisión."); return; }
    if (revEstatus === "APROBADO" && (!revDias || Number(revDias) < 1)) {
      setRevError("Indica los días aprobados."); return;
    }

    setRevLoading(true); setRevError("");
    try {
      await revisarJustificante(justificanteId, {
        estatus:            revEstatus,
        dias_aprobados:     revEstatus === "APROBADO" ? Number(revDias) : undefined,
        comentario_revision: revComentario.trim() || null,
      });
      setRevSuccess(true);
      setTimeout(() => navigate("/justificantes"), 1600);
    } catch (err) {
      setRevError(err.message || "Error al revisar la solicitud.");
    } finally {
      setRevLoading(false);
    }
  }

  if (loading) {
    return (
      <div className="page-stack">
        <div style={{ display: "flex", justifyContent: "center", padding: "80px", color: "var(--color-text-muted)" }}>
          <Loader size={28} style={{ animation: "spin 1s linear infinite" }} />
        </div>
      </div>
    );
  }

  if (loadError) {
    return (
      <div className="page-stack">
        <PageHeader title="Detalle de solicitud">
          <Link to="/justificantes" className="secondary-button">
            <ArrowLeft size={17} /> Volver
          </Link>
        </PageHeader>
        <div className="panel-card">
          <p style={{ color: "var(--color-danger-text)" }}>{loadError}</p>
        </div>
      </div>
    );
  }

  if (revSuccess) {
    return (
      <div className="page-stack">
        <div
          style={{
            display: "flex", flexDirection: "column", alignItems: "center",
            justifyContent: "center", gap: "20px", padding: "80px 24px",
            textAlign: "center",
          }}
        >
          <CheckCircle2 size={56} style={{ color: "var(--color-success-text)" }} />
          <h2 style={{ margin: 0 }}>Revisión registrada</h2>
          <p style={{ margin: 0, color: "var(--color-text-muted)" }}>Redirigiendo…</p>
        </div>
      </div>
    );
  }

  const d       = detalle;
  const isPend  = d?.estatus === "PENDIENTE";
  const canRev  = isPend && perms.canApprove;

  return (
    <div className="page-stack">
      <PageHeader
        title={`Solicitud · Folio ${d?.folio || `#${d?.id}`}`}
        description={`${d?.nombre_empleado} · ${d?.departamento || ""}`}
      >
        <div className="header-actions">
          <Link to="/justificantes" className="secondary-button">
            <ArrowLeft size={17} /> Volver
          </Link>
          <button
            type="button"
            className="secondary-button"
            disabled={pdfLoading}
            onClick={handleDescargarPdf}
          >
            {pdfLoading
              ? <Loader size={16} style={{ animation: "spin 1s linear infinite" }} />
              : <Download size={16} />}
            {pdfLoading ? "Generando…" : "Descargar PDF"}
          </button>
        </div>
      </PageHeader>

      {pdfError && (
        <div
          style={{
            padding: "12px 16px", borderRadius: "12px",
            background: "var(--color-danger-bg)", border: "1px solid #fca5a5",
            color: "var(--color-danger-text)", fontSize: "14px",
          }}
        >
          {pdfError}
        </div>
      )}

      <div
        style={{
          display: "grid",
          gridTemplateColumns: canRev ? "1fr 360px" : "1fr",
          gap: "22px",
          alignItems: "start",
        }}
      >
        {/* ── Columna izquierda: información ── */}
        <div style={{ display: "grid", gap: "18px" }}>

          {/* Encabezado del empleado */}
          <section className="panel-card">
            <div style={{ display: "flex", alignItems: "center", gap: "16px" }}>
              <div
                style={{
                  width: "52px", height: "52px", borderRadius: "50%",
                  background: "var(--color-primary)",
                  color: "white", display: "grid", placeItems: "center",
                  fontSize: "22px", fontWeight: 700, flexShrink: 0,
                }}
              >
                {(d?.nombre_empleado || "?").charAt(0)}
              </div>
              <div style={{ flex: 1 }}>
                <div style={{ fontWeight: 700, fontSize: "17px" }}>{d?.nombre_empleado}</div>
                <div style={{ color: "var(--color-text-muted)", fontSize: "13px", marginTop: "2px" }}>
                  {d?.codigo_empleado}
                  {d?.departamento ? ` · ${d.departamento}` : ""}
                </div>
              </div>
              <span className={statusClass(d?.estatus)} style={{ fontSize: "14px", padding: "6px 14px" }}>
                {statusLabel(d?.estatus)}
              </span>
            </div>
          </section>

          {/* Detalles de la incidencia */}
          <section className="panel-card">
            <h3
              style={{
                margin: "0 0 4px 0", fontSize: "16px", fontWeight: 700,
                color: "var(--color-primary)",
              }}
            >
              Tipo de incidencia
            </h3>
            <div
              style={{
                fontSize: "18px", fontWeight: 700, marginBottom: "20px",
                padding: "12px 16px", borderRadius: "12px",
                background: "var(--color-primary-soft)",
                color: "var(--color-primary)",
              }}
            >
              {d?.tipo_justificante_nombre || d?.motivo}
            </div>

            <InfoRow icon={Calendar} label="Fecha de la incidencia" value={formatDate(d?.fecha_incidencia)} />
            <InfoRow icon={Hash} label="Días solicitados" value={d?.dias_solicitados} />

            {d?.estatus === "APROBADO" && (
              <InfoRow icon={CheckCircle2} label="Días aprobados" value={d?.dias_aprobados} />
            )}

            {d?.numero_documento && (
              <InfoRow
                icon={FileText}
                label={d?.etiqueta_numero_documento || "Número de documento"}
                value={d.numero_documento}
              />
            )}

            {d?.motivo && d?.tipo_justificante_codigo === "OTRO" && (
              <InfoRow icon={FileText} label="Motivo (Otro)" value={d.motivo} />
            )}

            {d?.descripcion && (
              <InfoRow icon={FileText} label="Observaciones" value={d.descripcion} />
            )}

            <InfoRow icon={Calendar} label="Fecha de solicitud" value={formatDateTime(d?.fecha_solicitud)} />
          </section>

          {/* Resolución (si ya fue revisado) */}
          {d?.estatus !== "PENDIENTE" && (
            <section className="panel-card">
              <h3
                style={{
                  margin: "0 0 16px 0", fontSize: "16px", fontWeight: 700,
                  color: "var(--color-primary)",
                }}
              >
                Resolución
              </h3>

              <div
                style={{
                  display: "flex", alignItems: "center", gap: "10px",
                  marginBottom: d?.comentario_revision ? "14px" : 0,
                }}
              >
                {d?.estatus === "APROBADO"
                  ? <CheckCircle2 size={22} style={{ color: "var(--color-success-text)" }} />
                  : <XCircle size={22} style={{ color: "var(--color-danger-text)" }} />}
                <div>
                  <div style={{ fontWeight: 700 }}>{statusLabel(d?.estatus)}</div>
                  {d?.estatus === "APROBADO" && d?.dias_aprobados > 0 && (
                    <div style={{ fontSize: "13px", color: "var(--color-text-muted)" }}>
                      {d.dias_aprobados} día(s) autorizado(s)
                    </div>
                  )}
                </div>
              </div>

              {d?.comentario_revision && (
                <div
                  style={{
                    padding: "12px 14px", borderRadius: "10px",
                    background: "var(--color-surface-soft)",
                    border: "1px solid var(--color-border-soft)",
                    fontSize: "14px",
                  }}
                >
                  {d.comentario_revision}
                </div>
              )}

              {d?.fecha_revision && (
                <div style={{ fontSize: "12px", color: "var(--color-text-muted)", marginTop: "10px" }}>
                  Revisado el {formatDateTime(d.fecha_revision)}
                </div>
              )}
            </section>
          )}
        </div>

        {/* ── Columna derecha: revisión (solo si puede aprobar y está pendiente) ── */}
        {canRev && (
          <section className="panel-card" style={{ position: "sticky", top: "24px" }}>
            <h3
              style={{
                margin: "0 0 20px 0", fontSize: "16px", fontWeight: 700,
                color: "var(--color-primary)",
              }}
            >
              Decisión
            </h3>

            {revError && (
              <div
                style={{
                  padding: "10px 14px", borderRadius: "10px",
                  background: "var(--color-danger-bg)", border: "1px solid #fca5a5",
                  color: "var(--color-danger-text)", fontSize: "13px",
                  marginBottom: "16px",
                }}
              >
                {revError}
              </div>
            )}

            <form onSubmit={handleRevisar} style={{ display: "grid", gap: "14px" }}>

              {/* Opciones de decisión */}
              {[
                { value: "APROBADO",  label: "Aprobar",   icon: CheckCircle2, color: "var(--color-success-text)", bg: "var(--color-success-bg)" },
                { value: "RECHAZADO", label: "Rechazar",  icon: XCircle,       color: "var(--color-danger-text)",  bg: "var(--color-danger-bg)"  },
                { value: "CANCELADO", label: "Cancelar",  icon: XCircle,       color: "var(--color-text-muted)",   bg: "var(--color-neutral-bg)" },
              ].map(({ value, label, icon: Icon, color, bg }) => (
                <label
                  key={value}
                  style={{
                    display: "flex", alignItems: "center", gap: "12px",
                    padding: "12px 14px", borderRadius: "12px", cursor: "pointer",
                    border: `2px solid ${revEstatus === value ? color : "var(--color-border)"}`,
                    background: revEstatus === value ? bg : "transparent",
                    transition: "all 0.15s",
                  }}
                >
                  <input
                    type="radio"
                    name="rev_estatus"
                    value={value}
                    checked={revEstatus === value}
                    onChange={() => setRevEstatus(value)}
                    style={{ display: "none" }}
                  />
                  <Icon size={18} style={{ color, flexShrink: 0 }} />
                  <span style={{ fontWeight: 600, fontSize: "14px", color }}>{label}</span>
                </label>
              ))}

              {/* Días aprobados */}
              {revEstatus === "APROBADO" && (
                <label style={{ display: "grid", gap: "6px", fontSize: "13px", fontWeight: 700 }}>
                  Días aprobados
                  <input
                    type="number"
                    min={1}
                    max={d?.dias_solicitados}
                    value={revDias}
                    onChange={(e) => setRevDias(e.target.value)}
                    style={{
                      border: "1px solid var(--color-border)", borderRadius: "12px",
                      padding: "10px 12px", fontSize: "14px", outline: "none",
                    }}
                  />
                  <span style={{ fontWeight: 400, color: "var(--color-text-muted)" }}>
                    Máximo: {d?.dias_solicitados} día(s)
                  </span>
                </label>
              )}

              {/* Comentario */}
              <label style={{ display: "grid", gap: "6px", fontSize: "13px", fontWeight: 700 }}>
                <span>
                  Comentario{" "}
                  <span style={{ fontWeight: 400, color: "var(--color-text-muted)" }}>(opcional)</span>
                </span>
                <textarea
                  rows={3}
                  value={revComentario}
                  onChange={(e) => setRevComentario(e.target.value)}
                  maxLength={1000}
                  placeholder="Escribe un comentario para el empleado…"
                  style={{
                    border: "1px solid var(--color-border)", borderRadius: "12px",
                    padding: "10px 12px", fontSize: "14px", outline: "none",
                    resize: "vertical",
                  }}
                />
              </label>

              <button
                type="submit"
                className="primary-button"
                disabled={revLoading || !revEstatus}
                style={{ width: "100%", justifyContent: "center" }}
              >
                {revLoading && <Loader size={16} style={{ animation: "spin 1s linear infinite" }} />}
                {revLoading ? "Guardando…" : "Guardar decisión"}
              </button>
            </form>
          </section>
        )}

        {/* Sin permiso de revisión — solo mostrar info de que está pendiente */}
        {!canRev && isPend && (
          <section className="panel-card" style={{ textAlign: "center" }}>
            <div
              style={{
                width: "48px", height: "48px", borderRadius: "50%",
                background: "var(--color-warning-bg)", margin: "0 auto 12px",
                display: "grid", placeItems: "center",
              }}
            >
              <Loader size={22} style={{ color: "var(--color-warning-text)" }} />
            </div>
            <div style={{ fontWeight: 700, fontSize: "15px" }}>En revisión</div>
            <div style={{ color: "var(--color-text-muted)", fontSize: "13px", marginTop: "4px" }}>
              Esta solicitud está pendiente de aprobación.
            </div>
          </section>
        )}
      </div>
    </div>
  );
}
