import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowLeft, CheckCircle2, FileCheck, Loader } from "lucide-react";

import PageHeader from "../../components/layout/PageHeader";
import { crearJustificante } from "../../api/justificantesApi";
import { catalogosApi } from "../../api/catalogosApi";
import { empleadosApi } from "../../api/empleadosApi";
import { useAuth } from "../../context/AuthContext";
import { getModulePermissions } from "../../utils/permissions";
import { MODULES } from "../../constants/permissions";
import { ROLES } from "../../constants/roles";

function getTodayISO() {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

export default function NuevoJustificantePage() {
  const { user }   = useAuth();
  const navigate   = useNavigate();
  const perms      = getModulePermissions(user?.role, MODULES.INCIDENCIAS);
  const isEmpleado = user?.role === ROLES.EMPLEADO;

  const [tipos,         setTipos]         = useState([]);
  const [empleados,     setEmpleados]     = useState([]);
  const [catLoaded,     setCatLoaded]     = useState(false);
  const [catLoading,    setCatLoading]    = useState(true);
  const [catError,      setCatError]      = useState("");

  const [empleadoId,    setEmpleadoId]    = useState(isEmpleado ? String(user?.empleadoId ?? "") : "");
  const [empBusqueda,   setEmpBusqueda]   = useState("");
  const [tipoId,        setTipoId]        = useState("");
  const [fecha,         setFecha]         = useState(getTodayISO());
  const [dias,          setDias]          = useState("1");
  const [numDoc,        setNumDoc]        = useState("");
  const [motivo,        setMotivo]        = useState("");
  const [descripcion,   setDescripcion]   = useState("");

  const [loading,  setLoading]  = useState(false);
  const [error,    setError]    = useState("");
  const [success,  setSuccess]  = useState(false);

  const submitRef = useRef(false);

  useEffect(() => {
    async function load() {
      setCatLoading(true);
      try {
        const reqs = isEmpleado
          ? [Promise.resolve(null), catalogosApi.listarTiposJustificante()]
          : [empleadosApi.listar({ estatus: "ACTIVO", limit: 300 }), catalogosApi.listarTiposJustificante()];
        const [empRes, tiposRes] = await Promise.all(reqs);
        if (!isEmpleado) setEmpleados(empRes?.items ?? empRes ?? []);
        setTipos(Array.isArray(tiposRes) ? tiposRes.filter((t) => t.activo) : []);
        setCatLoaded(true);
      } catch (err) {
        setCatError(err.message || "Error al cargar catálogos.");
      } finally {
        setCatLoading(false);
      }
    }
    load();
  }, []); // eslint-disable-line

  const tipoSel = tipos.find((t) => String(t.id) === tipoId) || null;

  function selectTipo(t) {
    setTipoId(String(t.id));
    setNumDoc("");
    if (t.codigo !== "OTRO") setMotivo(t.nombre);
    else setMotivo("");
  }

  async function handleSubmit(e) {
    e.preventDefault();
    if (submitRef.current) return;

    if (!empleadoId)        { setError("Selecciona el empleado."); return; }
    if (!tipoId)             { setError("Selecciona el tipo de incidencia."); return; }
    if (!fecha)              { setError("Indica la fecha de la incidencia."); return; }
    if (!motivo.trim())      { setError("El motivo es obligatorio."); return; }
    if (tipoSel?.requiere_numero_documento && !numDoc.trim()) {
      setError(`El campo "${tipoSel.etiqueta_numero_documento}" es obligatorio.`);
      return;
    }

    submitRef.current = true;
    setLoading(true);
    setError("");
    try {
      await crearJustificante({
        empleado_id:        Number(empleadoId),
        tipo_justificante_id: Number(tipoId),
        fecha_incidencia:   fecha,
        dias_solicitados:   Math.max(1, Number(dias) || 1),
        numero_documento:   numDoc.trim() || null,
        motivo:             motivo.trim(),
        descripcion:        descripcion.trim() || null,
      });
      setSuccess(true);
      setTimeout(() => navigate("/justificantes"), 1600);
    } catch (err) {
      setError(err.message || "Error al registrar la solicitud.");
      submitRef.current = false;
    } finally {
      setLoading(false);
    }
  }

  const empleadosFiltrados = empBusqueda.trim()
    ? empleados.filter((e) =>
        `${e.nombre_completo} ${e.codigo_empleado}`
          .toLowerCase()
          .includes(empBusqueda.toLowerCase())
      )
    : empleados;

  if (success) {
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
          <h2 style={{ margin: 0, color: "var(--color-text-strong)" }}>Solicitud registrada</h2>
          <p style={{ color: "var(--color-text-muted)", margin: 0 }}>
            La solicitud fue enviada correctamente. Redirigiendo…
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="page-stack">
      <PageHeader
        title="Nueva Solicitud de Justificante"
        description="Completa el formulario oficial de justificación de incidencias DAE / IPN."
      >
        <div className="header-actions">
          <Link to="/justificantes" className="secondary-button">
            <ArrowLeft size={17} /> Volver
          </Link>
        </div>
      </PageHeader>

      {catError && (
        <div className="panel-card" style={{ padding: "24px", color: "var(--color-danger-text)" }}>
          {catError}
        </div>
      )}

      {catLoading && (
        <div className="panel-card" style={{ padding: "40px", textAlign: "center", color: "var(--color-text-muted)" }}>
          <Loader size={28} style={{ animation: "spin 1s linear infinite" }} />
          <p style={{ marginTop: "12px" }}>Cargando catálogos…</p>
        </div>
      )}

      {catLoaded && (
        <form onSubmit={handleSubmit}>
          <div
            style={{
              display: "grid",
              gridTemplateColumns: "1fr 380px",
              gap: "22px",
              alignItems: "start",
            }}
          >
            {/* ── Panel izquierdo: tipos de incidencia ── */}
            <section className="panel-card" style={{ padding: 0, overflow: "hidden" }}>
              {/* Cabecera estilo tabla del formulario */}
              <div
                style={{
                  display: "grid",
                  gridTemplateColumns: "1fr auto",
                  background: "var(--color-primary-soft)",
                  borderBottom: "1px solid var(--color-border-soft)",
                  padding: "12px 20px",
                  fontWeight: 700,
                  fontSize: "13px",
                  letterSpacing: "0.04em",
                  color: "var(--color-primary)",
                }}
              >
                <span>TIPO DE INCIDENCIA</span>
                <span>SELECCIÓN</span>
              </div>

              {tipos.map((tipo, i) => {
                const sel = String(tipo.id) === tipoId;
                return (
                  <label
                    key={tipo.id}
                    style={{
                      display: "grid",
                      gridTemplateColumns: "1fr auto",
                      alignItems: "center",
                      gap: "16px",
                      padding: "14px 20px",
                      cursor: "pointer",
                      borderBottom: i < tipos.length - 1 ? "1px solid var(--color-border-soft)" : "none",
                      background: sel ? "var(--color-primary-soft)" : "transparent",
                      transition: "background 0.1s",
                    }}
                  >
                    <div>
                      <div
                        style={{
                          fontWeight: sel ? 700 : 500,
                          fontSize: "14px",
                          color: sel ? "var(--color-primary)" : "var(--color-text)",
                        }}
                      >
                        {tipo.nombre}
                      </div>
                      {tipo.descripcion && (
                        <div style={{ fontSize: "12px", color: "var(--color-text-muted)", marginTop: "2px" }}>
                          {tipo.descripcion}
                        </div>
                      )}
                      {sel && tipo.requiere_numero_documento && (
                        <div style={{ marginTop: "10px" }}>
                          <label
                            style={{
                              fontSize: "12px", fontWeight: 700,
                              color: "var(--color-primary)", display: "block", marginBottom: "6px",
                            }}
                          >
                            {tipo.etiqueta_numero_documento || "Número de documento"} *
                          </label>
                          <input
                            type="text"
                            value={numDoc}
                            onChange={(e) => setNumDoc(e.target.value)}
                            placeholder={tipo.etiqueta_numero_documento}
                            maxLength={80}
                            onClick={(e) => e.stopPropagation()}
                            style={{
                              border: "1px solid var(--color-primary)",
                              borderRadius: "10px",
                              padding: "8px 12px",
                              fontSize: "14px",
                              width: "100%",
                              outline: "none",
                              background: "white",
                            }}
                          />
                        </div>
                      )}
                    </div>

                    {/* Radio visual estilo formulario */}
                    <div
                      style={{
                        width: "26px", height: "26px",
                        border: `2px solid ${sel ? "var(--color-primary)" : "var(--color-border)"}`,
                        borderRadius: "50%",
                        display: "grid", placeItems: "center",
                        background: sel ? "var(--color-primary)" : "white",
                        flexShrink: 0,
                        transition: "all 0.15s",
                      }}
                    >
                      {sel && (
                        <div style={{ width: "10px", height: "10px", borderRadius: "50%", background: "white" }} />
                      )}
                    </div>

                    <input
                      type="radio"
                      name="tipo_justificante"
                      value={tipo.id}
                      checked={sel}
                      onChange={() => selectTipo(tipo)}
                      style={{ display: "none" }}
                    />
                  </label>
                );
              })}
            </section>

            {/* ── Panel derecho: datos ── */}
            <div style={{ display: "grid", gap: "18px" }}>

              {/* Empleado */}
              <section className="panel-card">
                <h3
                  style={{
                    margin: "0 0 16px 0", fontSize: "15px", fontWeight: 700,
                    color: "var(--color-primary)", display: "flex", alignItems: "center", gap: "8px",
                  }}
                >
                  <FileCheck size={18} />
                  Empleado
                </h3>

                {isEmpleado ? (
                  <div
                    style={{
                      background: "var(--color-surface-soft)",
                      border: "1px solid var(--color-border-soft)",
                      borderRadius: "12px",
                      padding: "12px 14px",
                      fontSize: "14px",
                      fontWeight: 600,
                    }}
                  >
                    {user?.fullName ?? "Mi perfil"}
                  </div>
                ) : (
                  <div style={{ display: "grid", gap: "10px" }}>
                    <input
                      type="text"
                      placeholder="Buscar por nombre o código…"
                      value={empBusqueda}
                      onChange={(e) => { setEmpBusqueda(e.target.value); setEmpleadoId(""); }}
                      style={{
                        border: "1px solid var(--color-border)",
                        borderRadius: "12px", padding: "10px 14px",
                        fontSize: "14px", outline: "none",
                      }}
                    />
                    <select
                      value={empleadoId}
                      onChange={(e) => setEmpleadoId(e.target.value)}
                      size={Math.min(6, Math.max(2, empleadosFiltrados.length))}
                      style={{
                        border: "1px solid var(--color-border)",
                        borderRadius: "12px", padding: "6px",
                        fontSize: "14px", outline: "none", height: "auto",
                      }}
                    >
                      <option value="">— Selecciona empleado —</option>
                      {empleadosFiltrados.map((emp) => (
                        <option key={emp.id} value={emp.id}>
                          {emp.nombre_completo} · {emp.codigo_empleado}
                        </option>
                      ))}
                    </select>
                  </div>
                )}
              </section>

              {/* Fecha y días */}
              <section className="panel-card">
                <h3
                  style={{
                    margin: "0 0 16px 0", fontSize: "15px", fontWeight: 700,
                    color: "var(--color-primary)",
                  }}
                >
                  Fecha e incidencia
                </h3>
                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "12px" }}>
                  <label style={{ display: "grid", gap: "6px", fontSize: "13px", fontWeight: 700 }}>
                    Fecha de la incidencia
                    <input
                      type="date"
                      value={fecha}
                      onChange={(e) => setFecha(e.target.value)}
                      style={{
                        border: "1px solid var(--color-border)", borderRadius: "12px",
                        padding: "10px 12px", fontSize: "14px", outline: "none",
                      }}
                    />
                  </label>
                  <label style={{ display: "grid", gap: "6px", fontSize: "13px", fontWeight: 700 }}>
                    Días a justificar
                    <input
                      type="number"
                      min={1} max={365}
                      value={dias}
                      onChange={(e) => setDias(e.target.value)}
                      style={{
                        border: "1px solid var(--color-border)", borderRadius: "12px",
                        padding: "10px 12px", fontSize: "14px", outline: "none",
                      }}
                    />
                  </label>
                </div>
              </section>

              {/* Motivo */}
              <section className="panel-card">
                <h3
                  style={{
                    margin: "0 0 16px 0", fontSize: "15px", fontWeight: 700,
                    color: "var(--color-primary)",
                  }}
                >
                  Motivo
                </h3>
                <div style={{ display: "grid", gap: "10px" }}>
                  <label style={{ display: "grid", gap: "6px", fontSize: "13px", fontWeight: 700 }}>
                    Descripción breve *
                    <input
                      type="text"
                      value={motivo}
                      onChange={(e) => setMotivo(e.target.value)}
                      placeholder="Describe brevemente la incidencia…"
                      maxLength={700}
                      style={{
                        border: "1px solid var(--color-border)", borderRadius: "12px",
                        padding: "10px 12px", fontSize: "14px", outline: "none",
                      }}
                    />
                  </label>
                  <label style={{ display: "grid", gap: "6px", fontSize: "13px", fontWeight: 700 }}>
                    <span>
                      Observaciones adicionales{" "}
                      <span style={{ fontWeight: 400, color: "var(--color-text-muted)" }}>(opcional)</span>
                    </span>
                    <textarea
                      rows={3}
                      value={descripcion}
                      onChange={(e) => setDescripcion(e.target.value)}
                      placeholder="Contexto adicional, referencias…"
                      maxLength={1000}
                      style={{
                        border: "1px solid var(--color-border)", borderRadius: "12px",
                        padding: "10px 12px", fontSize: "14px", outline: "none",
                        resize: "vertical",
                      }}
                    />
                  </label>
                </div>
              </section>

              {/* Error */}
              {error && (
                <div
                  style={{
                    padding: "12px 16px", borderRadius: "12px",
                    background: "var(--color-danger-bg)",
                    border: "1px solid #fca5a5",
                    color: "var(--color-danger-text)",
                    fontSize: "14px", fontWeight: 500,
                  }}
                >
                  {error}
                </div>
              )}

              {/* Acción */}
              <div style={{ display: "flex", gap: "10px", justifyContent: "flex-end" }}>
                <Link to="/justificantes" className="secondary-button">Cancelar</Link>
                <button
                  type="submit"
                  className="primary-button"
                  disabled={loading}
                  style={{ minWidth: "160px" }}
                >
                  {loading ? <Loader size={16} style={{ animation: "spin 1s linear infinite" }} /> : null}
                  {loading ? "Enviando…" : "Enviar solicitud"}
                </button>
              </div>
            </div>
          </div>
        </form>
      )}
    </div>
  );
}
