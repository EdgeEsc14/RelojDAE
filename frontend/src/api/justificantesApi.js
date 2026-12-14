import { apiRequest } from "./client";

export function getJustificantes({
  page = 1,
  pageSize = 20,
  estatus,
  tipoJustificanteId,
  empleadoId,
  fechaInicio,
  fechaFin,
  busqueda,
} = {}) {
  const params = new URLSearchParams();
  params.set("page", String(page));
  params.set("page_size", String(pageSize));

  if (estatus) params.set("estatus", estatus);
  if (tipoJustificanteId) params.set("tipo_justificante_id", String(tipoJustificanteId));
  if (empleadoId) params.set("empleado_id", String(empleadoId));
  if (fechaInicio) params.set("fecha_inicio", fechaInicio);
  if (fechaFin) params.set("fecha_fin", fechaFin);
  if (busqueda) params.set("busqueda", busqueda);

  return apiRequest(`/justificantes?${params.toString()}`);
}

export function getContadoresJustificantes() {
  return apiRequest("/justificantes/contadores");
}

export function getJustificante(justificanteId) {
  return apiRequest(`/justificantes/${justificanteId}`);
}

export function crearJustificante(data) {
  return apiRequest("/justificantes", {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export function revisarJustificante(justificanteId, data) {
  return apiRequest(`/justificantes/${justificanteId}/revisar`, {
    method: "PATCH",
    body: JSON.stringify(data),
  });
}

export async function descargarJustificantePdf(justificanteId) {
  const { getStoredToken } = await import("./authApi");
  const token = getStoredToken();
  const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000/api/v1";

  const response = await fetch(`${API_BASE_URL}/justificantes/${justificanteId}/pdf`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });

  if (!response.ok) {
    throw new Error(`Error al generar el PDF (HTTP ${response.status})`);
  }

  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `justificante_${justificanteId}.pdf`;
  a.click();
  URL.revokeObjectURL(url);
}
