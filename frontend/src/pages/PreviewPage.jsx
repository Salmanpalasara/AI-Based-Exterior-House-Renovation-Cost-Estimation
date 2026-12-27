import { useEffect, useMemo, useState } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import {
  AlertCircle,
  ArrowRight,
  Columns2,
  Layers,
  Loader2,
  RefreshCw,
  SlidersHorizontal,
  Sparkles,
  Wand2,
} from 'lucide-react'
import BeforeAfterSlider from '../components/BeforeAfterSlider'
import ProjectStepper from '../components/ProjectStepper'
import Toast from '../components/Toast'
import { projectsApi, redesignApi, systemApi } from '../services/api'
import { REGION_LABEL_MAP, extractApiError } from '../utils/constants'

export default function PreviewPage() {
  const { projectId } = useParams()
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()

  const [project, setProject] = useState(null)
  const [caps, setCaps] = useState(null)
  const [designVersion, setDesignVersion] = useState(Number(searchParams.get('design')) || 1)
  const [viewMode, setViewMode] = useState('slider') // slider | side_by_side
  const [blendStrength, setBlendStrength] = useState(0.76)
  const [generating, setGenerating] = useState(false)
  const [aiStatus, setAiStatus] = useState(null)
  const [toast, setToast] = useState(null)

  const showToast = (message, type = 'success') => {
    setToast({ message, type })
    setTimeout(() => setToast(null), 4500)
  }

  const loadProject = async () => {
    try {
      const data = await projectsApi.get(projectId)
      setProject(data)
      if (!searchParams.get('design') && data.active_design_version) {
        setDesignVersion(data.active_design_version)
      }
    } catch (err) {
      showToast(extractApiError(err), 'error')
    }
  }

  useEffect(() => {
    loadProject()
    systemApi.capabilities().then(setCaps).catch(() => {})
  }, [projectId])

  const designVersionsAvailable = useMemo(() => {
    const set = new Set([1, 2, 3])
    for (const a of project?.assignments || []) set.add(a.design_version)
    return Array.from(set).sort((a, b) => a - b)
  }, [project])

  const activeAssignments = useMemo(
    () => (project?.assignments || []).filter((a) => a.design_version === designVersion),
    [project, designVersion]
  )

  const activeRedesign = useMemo(() => {
    const list = (project?.redesigns || []).filter((rd) => rd.design_version === designVersion)
    return list[0] || null
  }, [project, designVersion])

  const handleGenerate = async (mode = 'mask_overlay') => {
    setGenerating(true)
    setAiStatus(null)
    try {
      const res = await redesignApi.generate(projectId, {
        design_version: designVersion,
        mode,
        blend_strength: blendStrength,
      })
      if (mode === 'ai_inpainting' && res.status !== 'completed') {
        setAiStatus(res)
        const isErr = res.status === 'error'
        showToast(
          isErr
            ? 'AI image could not be generated. Please use manual design instead.'
            : 'AI inpainting is not configured. See details below.',
          isErr ? 'error' : 'info'
        )
      } else {
        showToast(res.message || 'Redesigned preview generated!')
        await loadProject()
      }
    } catch (err) {
      const msg = extractApiError(err)
      if (mode === 'ai_inpainting') {
        setAiStatus({
          status: 'error',
          provider: caps?.ai_inpainting_provider || 'ai',
          message: `AI image could not be generated (${msg}). You can continue using the manual mask-based design overlay instead.`,
        })
      }
      showToast(msg, 'error')
    } finally {
      setGenerating(false)
    }
  }

  if (!project) {
    return (
      <div className="flex h-64 items-center justify-center text-slate-500">
        <Loader2 className="mr-2 h-5 w-5 animate-spin" /> Loading preview studio...
      </div>
    )
  }

  const redesignedSrc = activeRedesign?.image_path || project.redesigned_image_path

  return (
    <div className="space-y-6">
      <ProjectStepper
        projectId={project.id}
        projectName={project.project_name}
        currentStep="preview"
        completed={{
          upload: Boolean(project.original_image_path),
          regions: (project.regions?.length || 0) > 0,
          materials: (project.assignments?.length || 0) > 0,
          preview: Boolean(activeRedesign || project.redesigned_image_path),
          estimate: Object.keys(project.latest_estimates || {}).length > 0,
        }}
      />

      {/* Controls Bar */}
      <div className="card p-4 flex flex-wrap items-center justify-between gap-4">
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs font-bold uppercase tracking-wider text-slate-500 mr-1">
            Design Version:
          </span>
          {designVersionsAvailable.map((v) => {
            const hasAssign = (project.assignments || []).some((a) => a.design_version === v)
            return (
              <button
                key={v}
                onClick={() => setDesignVersion(v)}
                className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                  designVersion === v
                    ? 'bg-brand-600 text-white'
                    : hasAssign
                    ? 'bg-white border border-slate-300 text-slate-800 hover:bg-slate-50'
                    : 'bg-slate-50 border border-slate-200 text-slate-400'
                }`}
              >
                Design {v}
              </button>
            )
          })}
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <label className="flex items-center gap-2 text-xs text-slate-600">
            <SlidersHorizontal className="h-3.5 w-3.5" />
            Blend: <strong>{Math.round(blendStrength * 100)}%</strong>
            <input
              type="range"
              min={0.35}
              max={0.95}
              step={0.05}
              value={blendStrength}
              onChange={(e) => setBlendStrength(Number(e.target.value))}
              className="w-24 accent-brand-600"
            />
          </label>

          <button
            onClick={() => handleGenerate('mask_overlay')}
            disabled={generating || activeAssignments.length === 0}
            className="btn-primary !py-2 text-xs"
          >
            {generating ? <Loader2 className="h-4 w-4 animate-spin" /> : <RefreshCw className="h-4 w-4" />}
            {activeRedesign ? 'Regenerate Overlay' : 'Generate Redesign Preview'}
          </button>

          <button
            onClick={() => handleGenerate('ai_inpainting')}
            disabled={generating || activeAssignments.length === 0}
            className="btn-secondary !py-2 text-xs border-purple-200 text-purple-700 hover:bg-purple-50"
            title={caps?.ai_inpainting_status}
          >
            <Wand2 className="h-4 w-4" />
            Try AI Inpainting
          </button>
        </div>
      </div>

      {/* Honest AI Status / Error Message Box */}
      {aiStatus && (
        <div
          role="alert"
          className={`rounded-xl border p-4 text-xs space-y-2.5 ${
            aiStatus.status === 'error'
              ? 'border-rose-200 bg-rose-50 text-rose-900'
              : 'border-amber-200 bg-amber-50 text-amber-900'
          }`}
        >
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div className="flex items-start gap-2 flex-1 min-w-[240px]">
              <AlertCircle
                className={`h-4 w-4 shrink-0 mt-0.5 ${
                  aiStatus.status === 'error' ? 'text-rose-600' : 'text-amber-600'
                }`}
              />
              <div>
                <div className="font-bold">
                  {aiStatus.status === 'error'
                    ? 'AI Image Could Not Be Generated'
                    : 'Optional AI Image-to-Image Preview Not Active'}
                </div>
                <p className="mt-0.5">{aiStatus.message}</p>
              </div>
            </div>
            <button
              type="button"
              onClick={() => handleGenerate('mask_overlay')}
              disabled={generating || activeAssignments.length === 0}
              className="btn-primary !py-1.5 !px-3 text-xs shrink-0"
            >
              Use Manual Mask-Based Design
            </button>
          </div>
          {aiStatus.prompt_used && (
            <div
              className={`rounded-lg bg-white/80 p-2.5 border font-mono text-[11px] text-slate-700 ${
                aiStatus.status === 'error' ? 'border-rose-200' : 'border-amber-200'
              }`}
            >
              <strong>Generated Geometry-Preserving Prompt:</strong> {aiStatus.prompt_used}
            </div>
          )}
        </div>
      )}

      {/* Main Comparison Stage */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="space-y-3 lg:col-span-8">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <span className="rounded-full bg-amber-50 border border-amber-200 px-2.5 py-0.5 text-[11px] font-semibold text-amber-800">
                Visual Approximation — Not a Construction Drawing
              </span>
              {activeRedesign && (
                <span className="rounded-full bg-brand-50 border border-brand-200 px-2.5 py-0.5 text-[11px] font-semibold text-brand-700">
                  {activeRedesign.method === 'ai_inpainting' ? 'AI Conceptual Preview' : 'Mask-Based Overlay'}
                </span>
              )}
            </div>
            {redesignedSrc && (
              <div className="flex rounded-lg border border-slate-200 bg-white p-0.5">
                <button
                  onClick={() => setViewMode('slider')}
                  className={`rounded-md px-2.5 py-1 text-xs font-semibold ${
                    viewMode === 'slider' ? 'bg-brand-600 text-white' : 'text-slate-600'
                  }`}
                >
                  Slider
                </button>
                <button
                  onClick={() => setViewMode('side_by_side')}
                  className={`inline-flex items-center gap-1 rounded-md px-2.5 py-1 text-xs font-semibold ${
                    viewMode === 'side_by_side' ? 'bg-brand-600 text-white' : 'text-slate-600'
                  }`}
                >
                  <Columns2 className="h-3.5 w-3.5" />
                  Side-by-Side
                </button>
              </div>
            )}
          </div>

          {!redesignedSrc ? (
            <div className="card p-8 text-center">
              {project.original_image_path && (
                <img
                  src={project.original_image_path}
                  alt="Original house"
                  className="mx-auto max-h-80 rounded-xl border border-slate-200 object-contain mb-5"
                />
              )}
              <Sparkles className="mx-auto h-8 w-8 text-brand-500" />
              <h3 className="mt-2 text-lg font-bold text-slate-900">
                Ready to visualize Design {designVersion}
              </h3>
              <p className="mt-1 text-sm text-slate-500 max-w-md mx-auto">
                Click <strong>Generate Redesign Preview</strong> above to apply your selected
                materials only inside the masked building regions while keeping shadows and pixels
                outside untouched.
              </p>
            </div>
          ) : viewMode === 'slider' ? (
            <BeforeAfterSlider
              beforeSrc={project.original_image_path}
              afterSrc={redesignedSrc}
              beforeLabel="Original House"
              afterLabel={`Design ${designVersion} Preview`}
            />
          ) : (
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div className="card overflow-hidden">
                <div className="bg-slate-100 px-3 py-2 text-xs font-bold text-slate-700">
                  Before (Original Photograph)
                </div>
                <img
                  src={project.original_image_path}
                  alt="Original"
                  className="max-h-96 w-full object-contain bg-slate-900"
                />
              </div>
              <div className="card overflow-hidden">
                <div className="bg-brand-600 px-3 py-2 text-xs font-bold text-white">
                  After (Design {designVersion} Preview)
                </div>
                <img
                  src={redesignedSrc}
                  alt="Redesigned"
                  className="max-h-96 w-full object-contain bg-slate-900"
                />
              </div>
            </div>
          )}
        </div>

        {/* Right: Material Summary & Next Step */}
        <div className="space-y-4 lg:col-span-4">
          <div className="card p-4">
            <div className="mb-3 flex items-center justify-between">
              <h3 className="text-sm font-bold text-slate-900">
                Design {designVersion} Materials
              </h3>
              <Link
                to={`/projects/${project.id}/materials`}
                className="inline-flex items-center gap-1 text-xs font-semibold text-brand-600 hover:underline"
              >
                <Layers className="h-3.5 w-3.5" />
                Change Materials
              </Link>
            </div>

            {activeAssignments.length === 0 ? (
              <p className="text-xs text-slate-500">
                No materials assigned to Design {designVersion} yet. Go back to Materials &amp; Design to assign finishes.
              </p>
            ) : (
              <div className="space-y-2">
                {activeAssignments.map((a) => (
                  <div
                    key={a.id}
                    className="flex items-center gap-2.5 rounded-lg border border-slate-200 p-2.5"
                  >
                    {a.material_texture_path && (
                      <img
                        src={a.material_texture_path}
                        alt={a.material_name}
                        className="h-10 w-10 rounded-md border border-slate-200 object-cover shrink-0"
                      />
                    )}
                    <div className="min-w-0 flex-1">
                      <div className="truncate text-xs font-bold text-slate-900">
                        {a.region_label}
                      </div>
                      <div className="truncate text-[11px] text-slate-600">
                        {a.material_name}
                      </div>
                      <div className="text-[10px] text-slate-400">
                        {REGION_LABEL_MAP[a.region_type] || a.region_type}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          <button
            onClick={() => navigate(`/projects/${project.id}/estimate?design=${designVersion}`)}
            disabled={activeAssignments.length === 0}
            className="btn-accent w-full"
          >
            Continue to Area &amp; Cost Estimation
            <ArrowRight className="h-4 w-4" />
          </button>

          <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-[11px] text-slate-600 space-y-1">
            <div className="font-bold text-slate-800">About This Preview</div>
            <p>
              <strong>Approach A (Active):</strong> OpenCV/Pillow mask-based texture overlay with
              luminance-preserving blending keeps sunlight, shadows, and pixels outside selected
              regions unchanged.
            </p>
            <p>
              <strong>Approach B (Optional AI):</strong>{' '}
              {caps?.ai_inpainting_available
                ? `Configured (${caps.ai_inpainting_provider}).`
                : 'Not configured (requires API key in backend/.env).'}
            </p>
          </div>
        </div>
      </div>

      <Toast message={toast?.message} type={toast?.type} onClose={() => setToast(null)} />
    </div>
  )
}
