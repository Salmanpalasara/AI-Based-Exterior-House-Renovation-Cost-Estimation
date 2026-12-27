export const REGION_TYPES = [
  { value: 'main_wall', label: 'Main Wall', color: '#2563EB' },
  { value: 'balcony_wall', label: 'Balcony Wall', color: '#D97706' },
  { value: 'pillar', label: 'Pillar / Column', color: '#7C3AED' },
  { value: 'parapet_wall', label: 'Parapet Wall', color: '#0D9488' },
  { value: 'railing', label: 'Railing', color: '#0284C7' },
  { value: 'window', label: 'Window (Opening)', color: '#DC2626' },
  { value: 'door', label: 'Door (Opening)', color: '#E11D48' },
  { value: 'gate', label: 'Gate Area', color: '#475569' },
  { value: 'roof_edge', label: 'Roof Edge / Fascia', color: '#4F46E5' },
  { value: 'decorative_panel', label: 'Decorative Panel', color: '#B45309' },
  { value: 'other', label: 'Other Exterior Surface', color: '#64748B' },
]

export const REGION_COLOR_MAP = Object.fromEntries(
  REGION_TYPES.map((r) => [r.value, r.color])
)

export const REGION_LABEL_MAP = Object.fromEntries(
  REGION_TYPES.map((r) => [r.value, r.label])
)

export const STATUS_META = {
  draft: { label: 'Draft', cls: 'bg-slate-100 text-slate-700' },
  image_uploaded: { label: 'Image Validated', cls: 'bg-blue-50 text-blue-700 border border-blue-200' },
  regions_identified: { label: 'Regions Ready', cls: 'bg-indigo-50 text-indigo-700 border border-indigo-200' },
  materials_assigned: { label: 'Materials Selected', cls: 'bg-amber-50 text-amber-800 border border-amber-200' },
  preview_generated: { label: 'Preview Ready', cls: 'bg-purple-50 text-purple-700 border border-purple-200' },
  measured: { label: 'Measured', cls: 'bg-cyan-50 text-cyan-800 border border-cyan-200' },
  estimated: { label: 'Estimate Ready', cls: 'bg-emerald-50 text-emerald-700 border border-emerald-200' },
}

export const CONFIDENCE_BADGE = {
  'User measured': 'bg-emerald-50 text-emerald-700 border border-emerald-200',
  'Manual correction': 'bg-blue-50 text-blue-700 border border-blue-200',
  'Reference-based estimate': 'bg-amber-50 text-amber-800 border border-amber-200',
  'Assumption-based estimate': 'bg-rose-50 text-rose-700 border border-rose-200',
}

export function formatINR(value) {
  const num = Number(value || 0)
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 2,
  }).format(num)
}

export function formatDate(iso) {
  if (!iso) return '—'
  try {
    return new Date(iso).toLocaleDateString('en-IN', {
      day: '2-digit',
      month: 'short',
      year: 'numeric',
    })
  } catch {
    return iso
  }
}

export function extractApiError(err) {
  const detail = err?.response?.data?.detail
  if (!detail) return err?.message || 'Something went wrong. Please try again.'
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail.errors) && detail.errors.length > 0) return detail.errors.join(' ')
  if (Array.isArray(detail)) {
    return detail.map((d) => d.msg || String(d)).join('; ')
  }
  return JSON.stringify(detail)
}
