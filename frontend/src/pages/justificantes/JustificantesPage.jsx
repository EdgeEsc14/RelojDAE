import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Clock,
  Eye,
  FileCheck,
  FileX,
  Plus,
  Search,
  SlidersHorizontal,
  X,
} from "lucide-react";

import PageHeader from "../../components/layout/PageHeader";
import {
  getContadoresJustificantes,
  getJustificantes,
} from "../../api/justificantesApi";
import { useAuth } from "../../context/AuthContext";
import { getModulePermissions } from "../../utils/permissions";
import { MODULES } from "../../constants/permissions";

function formatDate(value) {
  if (!value) return "—";
  try {
    return new Date(value + "T00:00:00").toLocaleDateString("es-MX", {
      day: "2-digit", month: "short", year: "numeric",
    });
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
  return { PENDIENTE: "Pendiente", APROBADO: "Aprobado", RECHAZADO: "Rechazado", CANCELADO: "Cancelado" }[
    (s || "").toUpperCase()
  ] || s || "";
}

export default function JustificantesPage() {
  const { user } = useAuth();
  const perms    = getModulePermissions(user?.role, MODULES.INCIDENCIAS);

  const [items,      setItems]      = useState([]);
  const [total,      setTotal]      = useState(0);
  const [contadores, setContadores] = useState({});
  const [loading,    setLoading]    = useState(false);
  const [error,      setError]      = useState("");

  const [busqueda,     setBusqueda]     = useState("");
  const [filtroEstatus, setFiltroEstatus] = useState("");
  const [showFilters,  setShowFilters]  = useState(false);
  const [page,         setPage]         = useState(1);
  const [pageSize,     setPageSize]     = useState(20);

  useEffect(() => { loadContadores(); }, []);
  useEffect(() => { loadItems(); }, [page, pageSize, filtroEstatus]); // eslint-disable-line

  async function loadContadores() {
    try { setContadores(await getContadoresJustificantes()); }
    catch { /* silent */ }
  }

  async function loadItems() {
    setLoading(true); setError("");
    try {
      const data = await getJustificantes({
        page, pageSize,
        estatus:  filtroEstatus || undefined,
        busqueda: busqueda.trim() || undefined,
      });
      setItems(data.items || []);
      setTotal(data.total || 0);
    } catch (err) {
      setError(err.message || "Error al cargar justificantes.");
      setItems([]); setTotal(0);
    } finally { setLoading(false); }
  }

  function handleSearch(e) { e.preventDefault(); setPage(1); loadItems(); }

  const totalPages  = Math.max(1, Math.ceil(total / pageSize));
  const firstRecord = total === 0 ? 0 : (page - 1) * pageSize + 1;
  const lastRecord  = Math.min(page * pageSize, total);

  return (
    <div className="page-stack">
      <PageHeader
        title="Justificantes de Incidencias"
        description="Solicitudes de justificación del personal. Formulario oficial DAE / IPN."
      >
        <div className="header-actions">
          {perms.canCreate && (
            <Link to="/justificantes/nuevo" className="primary-button">
              <Plus size={17} />
              Nueva solicitud
            </Link>
          )}
        </div>
      </PageHeader>

      {/* Métricas */}
      <section className="metrics-grid four-columns">
        <article className="metric-card">
          <div className="metric-icon"><FileCheck size={22} /></div>
          <div>
            <p>Total</p>
            <strong>{contadores.total || 0}</strong>
            <span>Registradas</span>
          </div>
        </article>
        <article className="metric-card">
          <div className="metric-icon"><Clock size={22} /></div>
          <div>
            <p>Pendientes</p>
            <strong>{contadores.PENDIENTE || 0}</strong>
            <span>Requieren revisión</span>
          </div>
        </article>
        <article className="metric-card">
          <div className="metric-icon"><CheckCircle2 size={22} /></div>
          <div>
            <p>Aprobadas</p>
            <strong>{contadores.APROBADO || 0}</strong>
            <span>Autorizadas</span>
          </div>
        </article>
        <article className="metric-card">
          <div className="metric-icon"><FileX size={22} /></div>
          <div>
            <p>Rechazadas</p>
            <strong>{contadores.RECHAZADO || 0}</strong>
            <span>No autorizadas</span>
          </div>
        </article>
      </section>

      {/* Tabla */}
      <section className="panel-card">
        <form className="filters-row" onSubmit={handleSearch}>
          <div className="filter-search">
            <Search size={18} />
            <input
              type="text"
              placeholder="Buscar por empleado, tipo o motivo..."
              value={busqueda}
              onChange={(e) => setBusqueda(e.target.value)}
            />
          </div>
          <button className="secondary-button" type="submit">
            <Search size={17} /> Buscar
          </button>
          <button
            className="secondary-button" type="button"
            onClick={() => setShowFilters((v) => !v)}
          >
            <SlidersHorizontal size={17} /> Filtros
          </button>
        </form>

        {showFilters && (
          <div className="advanced-filters">
            <div className="filter-field">
              <label htmlFor="filter-estatus-just">Estatus</label>
              <select
                id="filter-estatus-just"
                value={filtroEstatus}
                onChange={(e) => { setFiltroEstatus(e.target.value); setPage(1); }}
              >
                <option value="">Todos</option>
                <option value="PENDIENTE">Pendiente</option>
                <option value="APROBADO">Aprobado</option>
                <option value="RECHAZADO">Rechazado</option>
                <option value="CANCELADO">Cancelado</option>
              </select>
            </div>
            <div className="filter-actions">
              <button
                className="secondary-button" type="button"
                onClick={() => { setBusqueda(""); setFiltroEstatus(""); setPage(1); }}
              >
                <X size={17} /> Limpiar
              </button>
            </div>
          </div>
        )}

        {error && (
          <div className="empty-state"><h3>Error</h3><p>{error}</p></div>
        )}
        {loading && (
          <div className="empty-state"><h3>Cargando…</h3><p>Consultando la base de datos.</p></div>
        )}

        {!loading && !error && items.length === 0 && (
          <div className="empty-state">
            <h3>Sin solicitudes</h3>
            <p>No existen justificantes con los filtros seleccionados.</p>
          </div>
        )}

        {!loading && items.length > 0 && (
          <>
            <div className="simple-table">
              <table>
                <thead>
                  <tr>
                    <th>Empleado</th>
                    <th>Tipo de incidencia</th>
                    <th>Fecha incidencia</th>
                    <th>Días sol.</th>
                    <th>Días apr.</th>
                    <th>Estatus</th>
                    <th>Fecha solicitud</th>
                    <th></th>
                  </tr>
                </thead>
                <tbody>
                  {items.map((item) => (
                    <tr key={item.id}>
                      <td>
                        <div className="employee-cell">
                          <div className="employee-avatar">
                            {(item.nombre_empleado || "?").charAt(0)}
                          </div>
                          <div>
                            <strong>{item.nombre_empleado}</strong>
                            <span>{item.codigo_empleado}</span>
                          </div>
                        </div>
                      </td>
                      <td><strong>{item.tipo_justificante_nombre || item.motivo}</strong></td>
                      <td>{formatDate(item.fecha_incidencia)}</td>
                      <td style={{ textAlign: "center" }}>{item.dias_solicitados}</td>
                      <td style={{ textAlign: "center" }}>
                        {item.estatus === "APROBADO"
                          ? <strong>{item.dias_aprobados}</strong>
                          : <span className="muted-table-text">—</span>}
                      </td>
                      <td>
                        <span className={statusClass(item.estatus)}>
                          {statusLabel(item.estatus)}
                        </span>
                      </td>
                      <td>
                        <span className="muted-table-text">
                          {formatDate(item.fecha_solicitud)}
                        </span>
                      </td>
                      <td>
                        <Link
                          to={`/justificantes/${item.id}`}
                          className="secondary-button"
                          style={{ padding: "6px 12px", fontSize: "13px" }}
                        >
                          <Eye size={15} /> Ver
                        </Link>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="pagination-bar">
              <div className="pagination-summary">
                Mostrando <strong>{firstRecord}</strong>–<strong>{lastRecord}</strong> de <strong>{total}</strong>
              </div>
              <div className="pagination-size">
                <label htmlFor="just-per-page">Filas</label>
                <select
                  id="just-per-page" value={pageSize}
                  onChange={(e) => { setPageSize(Number(e.target.value)); setPage(1); }}
                >
                  <option value={10}>10</option>
                  <option value={20}>20</option>
                  <option value={50}>50</option>
                </select>
              </div>
              <div className="pagination-controls">
                <button
                  className="pagination-button" type="button"
                  disabled={page === 1}
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                >
                  <ChevronLeft size={17} />
                </button>
                {Array.from({ length: Math.min(5, totalPages) }, (_, i) => {
                  let start = Math.max(1, page - 2);
                  if (start + 4 > totalPages) start = Math.max(1, totalPages - 4);
                  const num = start + i;
                  if (num > totalPages) return null;
                  return (
                    <button
                      key={num}
                      className={num === page ? "pagination-button active" : "pagination-button"}
                      type="button"
                      onClick={() => setPage(num)}
                    >
                      {num}
                    </button>
                  );
                })}
                <button
                  className="pagination-button" type="button"
                  disabled={page === totalPages}
                  onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                >
                  <ChevronRight size={17} />
                </button>
              </div>
            </div>
          </>
        )}
      </section>
    </div>
  );
}
