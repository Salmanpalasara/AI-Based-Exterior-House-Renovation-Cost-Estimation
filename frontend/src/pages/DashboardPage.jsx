import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import {
  ArrowRight,
  Calculator,
  Edit3,
  FileDown,
  FolderOpen,
  Image as ImageIcon,
  Layers,
  PenTool,
  PlusCircle,
  Sparkles,
  Trash2,
} from 'lucide-react'
import { projectsApi } from '../services/api'
import Toast from '../components/Toast'
import { STATUS_META, extractApiError, formatDate, formatINR } from '../utils/constants'

const WORKFLOW_STEPS = [
  { icon: ImageIcon, title: '1. Upload & Validate', desc: 'Upload a clear front exterior photo with quality checks.' },
  { icon: PenTool, title: '2. Select Regions', desc: 'Outline walls, balconies, pillars, windows & railings.' },
  { icon: Layers, title: '3. Choose Materials', desc: 'Assign paint, stone, tiles, textures, railings & panels.' },
  { icon: Sparkles, title: '4. Preview & Compare', desc: 'Generate mask-based or AI-assisted before/after previews.' },
  { icon: Calculator, title: '5. Estimate Costs', desc: 'Calculate areas, wastage, material & labour totals.' },
  { icon: FileDown, title: '6. Download PDF', desc: 'Export a 5-page report ready to share with contractors.' },
]

export default function DashboardPage() {
  const navigate = useNavigate()
  const [projects, setProjects] = useState([])
  const [loading, setLoading] = useState(true)
  const [toast, setToast] = useState(null)
  const [editingId, setEditingId] = useState(null)
  const [editName, setEditName] = useState('')

  const showToast = (message, type = 'success') => {
    setToast({ message, type })
    setTimeout(() => setToast(null), 4000)
  }

  const loadProjects = async () => {
    setLoading(true)
    try {
      const data = await projectsApi.list()
      setProjects(data)
    } catch (err) {
      showToast(extractApiError(err), 'error')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadProjects()
  }, [])

  const handleRename = async (id) => {
    if (!editName.trim()) return
    try {
      await projectsApi.update(id, { project_name: editName.trim() })
      setEditingId(null)
      showToast('Project name updated.')
      loadProjects()
    } catch (err) {
      showToast(extractApiError(err), 'error')
    }
  }

  const handleDelete = async (p) => {
    if (!window.confirm(`Delete project "${p.project_name}"? This cannot be undone.`)) return
    try {
      await projectsApi.remove(p.id)
      showToast('Project deleted.')
      loadProjects()
    } catch (err) {
      showToast(extractApiError(err), 'error')
    }
  }

  const nextRouteForProject = (p) => {
    if (!p.original_image_path) return `/projects/${p.id}/upload`
    if (p.region_count === 0) return `/projects/${p.id}/regions`
    if (p.project_status === 'regions_identified') return `/projects/${p.id}/materials`
    if (p.project_status === 'materials_assigned') return `/projects/${p.id}/preview`
    if (p.project_status === 'preview_generated' || p.project_status === 'measured')
      return `/projects/${p.id}/estimate`
    return `/projects/${p.id}/report`
  }

  return (
    <div className="space-y-8">
      {/* Hero */}
      <section className="overflow-hidden rounded-2xl bg-gradient-to-br from-brand-700 via-brand-600 to-slate-800 p-6 text-white shadow-md sm:p-8">
        <div className="flex flex-col justify-between gap-6 lg:flex-row lg:items-center">
          <div className="max-w-2xl space-y-3">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-white/15 px-3 py-1 text-xs font-semibold tracking-wide text-amber-200">
              <Sparkles className="h-3.5 w-3.5" />
              Exterior Renovation Planning &amp; Cost Estimation
            </span>
            <h1 className="text-2xl font-extrabold tracking-tight sm:text-4xl">
              Visualize your house exterior before renovation begins.
            </h1>
            <p className="text-sm text-slate-200 sm:text-base">
              Upload a photograph of your home, outline building sections, test paint, stone cladding,
              tiles, panels, and railings, generate before-and-after previews, estimate surface areas
              with transparent assumptions, and download a contractor-ready PDF report.
            </p>
            <div className="flex flex-wrap gap-3 pt-2">
              <Link to="/projects/new" className="btn-accent !px-5 !py-2.5 text-sm">
                <PlusCircle className="h-4 w-4" />
                Create New Project
              </Link>
              <Link
                to="/catalogue"
                className="inline-flex items-center gap-2 rounded-lg border border-white/25 bg-white/10 px-4 py-2.5 text-sm font-semibold text-white hover:bg-white/20 transition"
              >
                <Layers className="h-4 w-4" />
                Browse Material Catalogue
              </Link>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3 sm:min-w-[260px]">
            <div className="rounded-xl border border-white/15 bg-white/10 p-4 backdrop-blur-sm">
              <div className="text-2xl font-bold">{projects.length}</div>
              <div className="text-xs text-slate-200">Saved Projects</div>
            </div>
            <div className="rounded-xl border border-white/15 bg-white/10 p-4 backdrop-blur-sm">
              <div className="text-2xl font-bold">7</div>
              <div className="text-xs text-slate-200">Material Categories</div>
            </div>
            <div className="rounded-xl border border-white/15 bg-white/10 p-4 backdrop-blur-sm">
              <div className="text-2xl font-bold">3</div>
              <div className="text-xs text-slate-200">Design Presets</div>
            </div>
            <div className="rounded-xl border border-white/15 bg-white/10 p-4 backdrop-blur-sm">
              <div className="text-2xl font-bold">5-Page</div>
              <div className="text-xs text-slate-200">PDF Report Export</div>
            </div>
          </div>
        </div>
      </section>

      {/* Workflow Overview */}
      <section>
        <h2 className="mb-3 text-sm font-bold uppercase tracking-wider text-slate-500">
          How It Works
        </h2>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
          {WORKFLOW_STEPS.map((s) => {
            const Icon = s.icon
            return (
              <div key={s.title} className="card p-4">
                <div className="mb-2 flex h-8 w-8 items-center justify-center rounded-lg bg-brand-50 text-brand-600">
                  <Icon className="h-4 w-4" />
                </div>
                <div className="text-xs font-bold text-slate-900">{s.title}</div>
                <p className="mt-1 text-xs leading-relaxed text-slate-500">{s.desc}</p>
              </div>
            )
          })}
        </div>
      </section>

      {/* Saved Projects */}
      <section>
        <div className="mb-4 flex items-center justify-between">
          <div>
            <h2 className="text-xl font-bold text-slate-900">Your Renovation Projects</h2>
            <p className="text-xs text-slate-500">
              All regions, material selections, measurements, design versions, and estimates are saved automatically.
            </p>
          </div>
          <Link to="/projects/new" className="btn-primary !py-2 text-xs sm:text-sm">
            <PlusCircle className="h-4 w-4" />
            New Project
          </Link>
        </div>

        {loading ? (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
            {[1, 2, 3].map((i) => (
              <div key={i} className="card h-64 animate-pulse bg-slate-100" />
            ))}
          </div>
        ) : projects.length === 0 ? (
          <div className="card flex flex-col items-center justify-center px-6 py-16 text-center">
            <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-brand-50 text-brand-600">
              <FolderOpen className="h-7 w-7" />
            </div>
            <h3 className="text-lg font-bold text-slate-900">No renovation projects yet</h3>
            <p className="mt-1 max-w-md text-sm text-slate-500">
              Start by creating a project and uploading your own house photograph — or try our
              built-in sample modern house image for a quick walkthrough.
            </p>
            <Link to="/projects/new" className="btn-primary mt-5">
              <PlusCircle className="h-4 w-4" />
              Create Your First Project
            </Link>
          </div>
        ) : (
          <div className="grid grid-cols-1 gap-5 md:grid-cols-2 lg:grid-cols-3">
            {projects.map((p) => {
              const status = STATUS_META[p.project_status] || STATUS_META.draft
              const thumb = p.redesigned_image_path || p.original_image_path
              return (
                <article key={p.id} className="card flex flex-col overflow-hidden transition hover:shadow-md">
                  <div className="relative h-44 bg-slate-200">
                    {thumb ? (
                      <img
                        src={thumb}
                        alt={p.project_name}
                        className="h-full w-full object-cover"
                      />
                    ) : (
                      <div className="flex h-full flex-col items-center justify-center text-slate-400">
                        <ImageIcon className="h-8 w-8" />
                        <span className="mt-1 text-xs">No photo uploaded</span>
                      </div>
                    )}
                    <span
                      className={`absolute left-3 top-3 rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${status.cls}`}
                    >
                      {status.label}
                    </span>
                    {p.redesigned_image_path && (
                      <span className="absolute right-3 top-3 rounded-full bg-brand-600/90 px-2 py-0.5 text-[10px] font-semibold text-white">
                        Preview Ready
                      </span>
                    )}
                  </div>

                  <div className="flex flex-1 flex-col p-4">
                    {editingId === p.id ? (
                      <div className="flex gap-2">
                        <input
                          value={editName}
                          onChange={(e) => setEditName(e.target.value)}
                          className="input-field !py-1.5"
                          autoFocus
                          onKeyDown={(e) => e.key === 'Enter' && handleRename(p.id)}
                        />
                        <button onClick={() => handleRename(p.id)} className="btn-primary !px-3 !py-1.5 text-xs">
                          Save
                        </button>
                      </div>
                    ) : (
                      <h3 className="text-base font-bold text-slate-900 line-clamp-1">
                        {p.project_name}
                      </h3>
                    )}

                    <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-slate-500">
                      <span>Created {formatDate(p.created_at)}</span>
                      <span>• {p.region_count} regions</span>
                    </div>

                    {p.latest_grand_total != null && (
                      <div className="mt-3 rounded-lg bg-emerald-50 px-3 py-2 text-xs font-semibold text-emerald-800 border border-emerald-200">
                        Estimated Total: {formatINR(p.latest_grand_total)}
                      </div>
                    )}

                    <div className="mt-auto flex items-center justify-between gap-2 pt-4">
                      <button
                        onClick={() => navigate(nextRouteForProject(p))}
                        className="btn-primary flex-1 !py-2 text-xs"
                      >
                        Open Project
                        <ArrowRight className="h-3.5 w-3.5" />
                      </button>
                      <button
                        onClick={() => {
                          setEditingId(p.id)
                          setEditName(p.project_name)
                        }}
                        title="Rename Project"
                        className="btn-secondary !p-2"
                      >
                        <Edit3 className="h-4 w-4" />
                      </button>
                      <button
                        onClick={() => handleDelete(p)}
                        title="Delete Project"
                        className="btn-secondary !p-2 text-rose-600 hover:bg-rose-50 hover:border-rose-200"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                  </div>
                </article>
              )
            })}
          </div>
        )}
      </section>

      <Toast message={toast?.message} type={toast?.type} onClose={() => setToast(null)} />
    </div>
  )
}
