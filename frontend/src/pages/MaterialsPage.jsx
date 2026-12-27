import { useEffect, useMemo, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import {
  ArrowRight,
  Check,
  Loader2,
  Plus,
  Sparkles,
  Trash2,
} from 'lucide-react'
import ProjectStepper from '../components/ProjectStepper'
import Toast from '../components/Toast'
import { assignmentsApi, materialsApi, projectsApi } from '../services/api'
import {
  REGION_COLOR_MAP,
  REGION_LABEL_MAP,
  extractApiError,
  formatINR,
} from '../utils/constants'

export default function MaterialsPage() {
  const { projectId } = useParams()
  const navigate = useNavigate()

  const [project, setProject] = useState(null)
  const [materials, setMaterials] = useState([])
  const [designVersion, setDesignVersion] = useState(1)
  const [selectedRegionId, setSelectedRegionId] = useState(null)
  const [categoryFilter, setCategoryFilter] = useState('All')
  const [applying, setApplying] = useState(false)
  const [toast, setToast] = useState(null)

  const showToast = (message, type = 'success') => {
    setToast({ message, type })
    setTimeout(() => setToast(null), 4000)
  }

  const loadData = async () => {
    try {
      const [proj, mats] = await Promise.all([
        projectsApi.get(projectId),
        materialsApi.list(),
      ])
      setProject(proj)
      setMaterials(mats)
      setDesignVersion(proj.active_design_version || 1)
      const firstPaintable = (proj.regions || []).find(
        (r) => !['window', 'door'].includes(r.region_type)
      )
      if (firstPaintable && !selectedRegionId) {
        setSelectedRegionId(firstPaintable.id)
      }
    } catch (err) {
      showToast(extractApiError(err), 'error')
    }
  }

  useEffect(() => {
    loadData()
  }, [projectId])

  const assignableRegions = useMemo(
    () => (project?.regions || []).filter((r) => !['window', 'door'].includes(r.region_type)),
    [project]
  )

  const versionAssignments = useMemo(() => {
    const map = {}
    for (const a of project?.assignments || []) {
      if (a.design_version === designVersion) {
        map[a.region_id] = a
      }
    }
    return map
  }, [project, designVersion])

  const categories = useMemo(() => {
    const uniq = Array.from(new Set(materials.map((m) => m.category)))
    return ['All', ...uniq]
  }, [materials])

  const filteredMaterials = useMemo(
    () =>
      categoryFilter === 'All'
        ? materials
        : materials.filter((m) => m.category === categoryFilter),
    [materials, categoryFilter]
  )

  const handleApplyMaterial = async (material) => {
    if (!selectedRegionId) {
      showToast('Please select a building region on the left first.', 'error')
      return
    }
    setApplying(true)
    try {
      await assignmentsApi.upsert(projectId, {
        region_id: selectedRegionId,
        material_id: material.id,
        design_version: designVersion,
        design_name: `Design ${designVersion}`,
      })
      const refreshed = await projectsApi.get(projectId)
      setProject(refreshed)
      showToast(`Applied "${material.material_name}" to Design ${designVersion}.`)
    } catch (err) {
      showToast(extractApiError(err), 'error')
    } finally {
      setApplying(false)
    }
  }

  const handleRemoveAssignment = async (asgnId) => {
    try {
      await assignmentsApi.remove(projectId, asgnId)
      const refreshed = await projectsApi.get(projectId)
      setProject(refreshed)
      showToast('Material assignment removed.')
    } catch (err) {
      showToast(extractApiError(err), 'error')
    }
  }

  const handleApplyPreset = async (preset) => {
    setApplying(true)
    try {
      await assignmentsApi.applyPreset(projectId, {
        preset_id: preset.id,
        design_version: preset.design_version,
        design_name: preset.design_name,
      })
      const refreshed = await projectsApi.get(projectId)
      setProject(refreshed)
      setDesignVersion(preset.design_version)
      showToast(`Applied preset "${preset.design_name}".`)
    } catch (err) {
      showToast(extractApiError(err), 'error')
    } finally {
      setApplying(false)
    }
  }

  if (!project) {
    return (
      <div className="flex h-64 items-center justify-center text-slate-500">
        <Loader2 className="mr-2 h-5 w-5 animate-spin" /> Loading materials...
      </div>
    )
  }

  const assignedCount = Object.keys(versionAssignments).length

  return (
    <div className="space-y-6">
      <ProjectStepper
        projectId={project.id}
        projectName={project.project_name}
        currentStep="materials"
        completed={{
          upload: Boolean(project.original_image_path),
          regions: (project.regions?.length || 0) > 0,
          materials: assignedCount > 0,
          preview: Boolean(project.redesigned_image_path),
          estimate: Object.keys(project.latest_estimates || {}).length > 0,
        }}
      />

      {/* Design Presets */}
      <section className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-base font-bold text-slate-900">Quick Design Combinations</h2>
            <p className="text-xs text-slate-500">
              One-click presets assign curated exterior materials across all identified regions. You can customize any section below.
            </p>
          </div>
          <div className="flex items-center gap-1.5">
            {[1, 2, 3].map((v) => (
              <button
                key={v}
                onClick={() => setDesignVersion(v)}
                className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                  designVersion === v
                    ? 'bg-brand-600 text-white shadow-sm'
                    : 'bg-white border border-slate-200 text-slate-600 hover:bg-slate-50'
                }`}
              >
                Design {v}
              </button>
            ))}
            <button
              onClick={() => setDesignVersion((v) => Math.max(4, v + 1))}
              className="btn-secondary !py-1.5 !px-2 text-xs"
              title="Add custom design version"
            >
              <Plus className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>

        <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
          {(project.presets || []).map((preset) => (
            <div key={preset.id} className="card flex flex-col justify-between p-4 border-slate-200 hover:border-brand-300 transition">
              <div>
                <div className="flex items-center justify-between">
                  <span className="inline-flex items-center gap-1 text-xs font-bold text-brand-700">
                    <Sparkles className="h-3.5 w-3.5" />
                    {preset.design_name}
                  </span>
                </div>
                <p className="mt-1 text-xs text-slate-500">{preset.description}</p>
              </div>
              <button
                onClick={() => handleApplyPreset(preset)}
                disabled={applying || assignableRegions.length === 0}
                className="btn-secondary mt-3 !py-1.5 text-xs w-full"
              >
                Apply to Design {preset.design_version}
              </button>
            </div>
          ))}
        </div>
      </section>

      {/* Main Split Workspace */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Left: Regions for active design version */}
        <div className="space-y-3 lg:col-span-4">
          <div className="card p-4">
            <h3 className="text-sm font-bold text-slate-900">
              Building Sections — Design {designVersion}
            </h3>
            <p className="text-xs text-slate-500 mt-0.5">
              Select a region, then click <strong>Apply Material</strong> on any item in the catalogue.
            </p>

            {assignableRegions.length === 0 ? (
              <div className="mt-4 rounded-lg border border-dashed border-slate-200 bg-slate-50 p-4 text-xs text-slate-500 text-center">
                No surface regions found yet. Add walls, balconies, pillars, or railings first.
              </div>
            ) : (
              <div className="mt-3 space-y-2">
                {assignableRegions.map((r) => {
                  const asgn = versionAssignments[r.id]
                  const isSel = r.id === selectedRegionId
                  return (
                    <div
                      key={r.id}
                      onClick={() => setSelectedRegionId(r.id)}
                      className={`cursor-pointer rounded-xl border p-3 transition ${
                        isSel
                          ? 'border-brand-600 bg-brand-50/70 ring-1 ring-brand-500'
                          : 'border-slate-200 bg-white hover:bg-slate-50'
                      }`}
                    >
                      <div className="flex items-start justify-between gap-2">
                        <div className="flex items-center gap-2 min-w-0">
                          <span
                            className="h-3 w-3 shrink-0 rounded-full"
                            style={{ backgroundColor: REGION_COLOR_MAP[r.region_type] || '#64748B' }}
                          />
                          <div className="min-w-0">
                            <div className="truncate text-xs font-bold text-slate-900">{r.label}</div>
                            <div className="text-[11px] text-slate-500">
                              {REGION_LABEL_MAP[r.region_type] || r.region_type}
                            </div>
                          </div>
                        </div>
                        {asgn && (
                          <button
                            onClick={(e) => {
                              e.stopPropagation()
                              handleRemoveAssignment(asgn.id)
                            }}
                            className="rounded p-1 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                            title="Remove material"
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
                        )}
                      </div>

                      {asgn ? (
                        <div className="mt-2 flex items-center gap-2 rounded-lg bg-white p-1.5 border border-slate-200">
                          {asgn.material_texture_path && (
                            <img
                              src={asgn.material_texture_path}
                              alt={asgn.material_name}
                              className="h-7 w-7 rounded object-cover border border-slate-200"
                            />
                          )}
                          <div className="min-w-0 flex-1">
                            <div className="truncate text-[11px] font-semibold text-slate-800">
                              {asgn.material_name}
                            </div>
                            <div className="text-[10px] text-slate-500">
                              {formatINR(asgn.selected_material_rate)} / {asgn.material_unit}
                            </div>
                          </div>
                          <Check className="h-4 w-4 text-emerald-600 shrink-0" />
                        </div>
                      ) : (
                        <div className="mt-2 text-[11px] italic text-slate-400">
                          No material assigned yet
                        </div>
                      )}
                    </div>
                  )
                })}
              </div>
            )}

            <button
              onClick={() => navigate(`/projects/${project.id}/preview?design=${designVersion}`)}
              disabled={assignedCount === 0}
              className="btn-accent mt-4 w-full"
            >
              Generate Preview ({assignedCount} assigned)
              <ArrowRight className="h-4 w-4" />
            </button>
          </div>
        </div>

        {/* Right: Material Catalogue */}
        <div className="space-y-4 lg:col-span-8">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex flex-wrap gap-1.5">
              {categories.map((cat) => (
                <button
                  key={cat}
                  onClick={() => setCategoryFilter(cat)}
                  className={`rounded-full px-3 py-1.5 text-xs font-semibold transition ${
                    categoryFilter === cat
                      ? 'bg-brand-600 text-white'
                      : 'bg-white border border-slate-200 text-slate-600 hover:bg-slate-50'
                  }`}
                >
                  {cat}
                </button>
              ))}
            </div>
            <span className="rounded-md bg-amber-50 px-2.5 py-1 text-[11px] font-semibold text-amber-800 border border-amber-200">
              Editable sample rates (INR)
            </span>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            {filteredMaterials.map((mat) => {
              const isAssignedHere =
                selectedRegionId && versionAssignments[selectedRegionId]?.material_id === mat.id
              return (
                <div
                  key={mat.id}
                  className={`card overflow-hidden flex flex-col ${
                    isAssignedHere ? 'ring-2 ring-emerald-500 border-emerald-300' : ''
                  }`}
                >
                  <div className="flex gap-3 p-4">
                    <img
                      src={mat.texture_path}
                      alt={mat.material_name}
                      className="h-20 w-20 shrink-0 rounded-lg border border-slate-200 object-cover"
                    />
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <span className="text-[10px] font-bold uppercase tracking-wider text-brand-600">
                          {mat.category}
                        </span>
                        {(mat.appearance_mode === 'image' || !mat.color_hex) && (
                          <span className="rounded bg-sky-50 px-1.5 py-0.5 text-[9px] font-semibold text-sky-700 border border-sky-200">
                            Image
                          </span>
                        )}
                      </div>
                      <h4 className="text-sm font-bold text-slate-900 leading-snug">
                        {mat.material_name}
                      </h4>
                      <p className="mt-1 text-xs text-slate-500 line-clamp-2">{mat.description}</p>
                    </div>
                  </div>
                  <div className="mt-auto border-t border-slate-100 bg-slate-50/70 px-4 py-3 flex items-center justify-between gap-2">
                    <div className="text-xs">
                      <div className="font-bold text-slate-900">
                        {formatINR(mat.material_rate)} <span className="font-normal text-slate-500">/ {mat.unit}</span>
                      </div>
                      <div className="text-[11px] text-slate-500">
                        Coverage: {mat.coverage} sq.ft • Labour: {formatINR(mat.labour_rate)}/{mat.labour_method === 'quantity' ? mat.unit : 'sq.ft'}
                      </div>
                    </div>
                    <button
                      onClick={() => handleApplyMaterial(mat)}
                      disabled={applying || !selectedRegionId}
                      className={`!py-1.5 !px-3 text-xs shrink-0 ${
                        isAssignedHere ? 'btn-secondary border-emerald-300 text-emerald-700' : 'btn-primary'
                      }`}
                    >
                      {isAssignedHere ? 'Applied ✓' : 'Apply Material'}
                    </button>
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      </div>

      <Toast message={toast?.message} type={toast?.type} onClose={() => setToast(null)} />
    </div>
  )
}
