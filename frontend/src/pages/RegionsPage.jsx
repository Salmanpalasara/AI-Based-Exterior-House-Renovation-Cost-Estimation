import { useEffect, useMemo, useRef, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { Circle, Image as KonvaImage, Layer, Line, Stage } from 'react-konva'
import {
  ArrowRight,
  CheckCircle2,
  Loader2,
  MousePointer2,
  PenTool,
  Save,
  Trash2,
  Undo2,
  Wand2,
} from 'lucide-react'
import ProjectStepper from '../components/ProjectStepper'
import Toast from '../components/Toast'
import { projectsApi, regionsApi, systemApi } from '../services/api'
import {
  REGION_COLOR_MAP,
  REGION_LABEL_MAP,
  REGION_TYPES,
  extractApiError,
} from '../utils/constants'

export default function RegionsPage() {
  const { projectId } = useParams()
  const navigate = useNavigate()
  const containerRef = useRef(null)

  const [project, setProject] = useState(null)
  const [regions, setRegions] = useState([])
  const [caps, setCaps] = useState(null)
  const [imageEl, setImageEl] = useState(null)
  const [stageSize, setStageSize] = useState({ width: 760, height: 500 })

  const [mode, setMode] = useState('draw') // draw | select | assist
  const [draftPoints, setDraftPoints] = useState([]) // [[x, y], ...] in ORIGINAL image coordinates
  const [draftType, setDraftType] = useState('main_wall')
  const [draftLabel, setDraftLabel] = useState('')
  const [draftSource, setDraftSource] = useState('manual')
  const [assistNotice, setAssistNotice] = useState(null)

  const [selectedId, setSelectedId] = useState(null)
  const [saving, setSaving] = useState(false)
  const [assisting, setAssisting] = useState(false)
  const [toast, setToast] = useState(null)

  const showToast = (message, type = 'success') => {
    setToast({ message, type })
    setTimeout(() => setToast(null), 4000)
  }

  const loadProject = async () => {
    try {
      const data = await projectsApi.get(projectId)
      setProject(data)
      setRegions(data.regions || [])
      if (data.original_image_path) {
        const img = new window.Image()
        img.crossOrigin = 'anonymous'
        img.onload = () => setImageEl(img)
        img.src = data.original_image_path
      }
    } catch (err) {
      showToast(extractApiError(err), 'error')
    }
  }

  useEffect(() => {
    loadProject()
    systemApi.capabilities().then(setCaps).catch(() => {})
  }, [projectId])

  // Compute responsive canvas size maintaining original aspect ratio
  useEffect(() => {
    if (!imageEl) return
    const updateSize = () => {
      const maxW = containerRef.current ? containerRef.current.clientWidth : 760
      const width = Math.max(300, Math.min(maxW, 920))
      const height = Math.round((width / imageEl.naturalWidth) * imageEl.naturalHeight)
      setStageSize({ width, height })
    }
    updateSize()
    window.addEventListener('resize', updateSize)
    return () => window.removeEventListener('resize', updateSize)
  }, [imageEl])

  const scaleX = imageEl ? stageSize.width / imageEl.naturalWidth : 1
  const scaleY = imageEl ? stageSize.height / imageEl.naturalHeight : 1

  const toCanvas = (pt) => [pt[0] * scaleX, pt[1] * scaleY]
  const toImage = (cx, cy) => [
    Math.max(0, Math.min(imageEl.naturalWidth - 1, Math.round((cx / scaleX) * 10) / 10)),
    Math.max(0, Math.min(imageEl.naturalHeight - 1, Math.round((cy / scaleY) * 10) / 10)),
  ]

  const selectedRegion = useMemo(
    () => regions.find((r) => r.id === selectedId) || null,
    [regions, selectedId]
  )

  const handleStageClick = async (e) => {
    if (!imageEl) return
    const stage = e.target.getStage()
    const pointer = stage.getPointerPosition()
    if (!pointer) return

    // Avoid firing canvas click when dragging vertex handles
    if (e.target.name() === 'vertex-handle') return

    const [ix, iy] = toImage(pointer.x, pointer.y)

    if (mode === 'draw') {
      // Snap-close if clicking near first vertex with >=3 points
      if (draftPoints.length >= 3) {
        const [fx, fy] = toCanvas(draftPoints[0])
        if (Math.hypot(pointer.x - fx, pointer.y - fy) < 14) {
          return
        }
      }
      setDraftPoints((prev) => [...prev, [ix, iy]])
      setDraftSource('manual')
    } else if (mode === 'assist') {
      setAssisting(true)
      setAssistNotice(null)
      try {
        const res = await regionsApi.assistSegment(projectId, {
          point_x: ix,
          point_y: iy,
          box_padding: Math.round(Math.min(imageEl.naturalWidth, imageEl.naturalHeight) * 0.16),
          method: 'auto',
        })
        setDraftPoints(res.polygon_coordinates)
        setDraftSource(res.is_ai_model ? 'ai_assisted' : 'cv_assisted')
        setAssistNotice(res)
        setMode('draw')
        showToast(
          res.is_ai_model
            ? 'SAM suggested a boundary — review label & click Save Region.'
            : 'OpenCV GrabCut suggested a boundary — review vertices & click Save Region.',
          'info'
        )
      } catch (err) {
        showToast(extractApiError(err), 'error')
      } finally {
        setAssisting(false)
      }
    }
  }

  const handleSaveDraftRegion = async () => {
    if (draftPoints.length < 3) {
      showToast('Add at least 3 points to form a region polygon.', 'error')
      return
    }
    const autoLabel =
      draftLabel.trim() ||
      `${REGION_LABEL_MAP[draftType] || draftType} ${regions.filter((r) => r.region_type === draftType).length + 1}`

    setSaving(true)
    try {
      const created = await regionsApi.create(projectId, {
        label: autoLabel,
        region_type: draftType,
        polygon_coordinates: draftPoints,
        confirmation_status: true,
        source_type: draftSource,
      })
      setRegions((prev) => [...prev, created])
      setDraftPoints([])
      setDraftLabel('')
      setAssistNotice(null)
      setSelectedId(created.id)
      showToast(`Saved region "${created.label}".`)
    } catch (err) {
      showToast(extractApiError(err), 'error')
    } finally {
      setSaving(false)
    }
  }

  const handleVertexDragEnd = async (region, idx, e) => {
    const newPt = toImage(e.target.x(), e.target.y())
    const updatedPoly = region.polygon_coordinates.map((pt, i) => (i === idx ? newPt : pt))
    // Optimistically update UI
    setRegions((prev) =>
      prev.map((r) => (r.id === region.id ? { ...r, polygon_coordinates: updatedPoly } : r))
    )
    try {
      const saved = await regionsApi.update(projectId, region.id, {
        polygon_coordinates: updatedPoly,
      })
      setRegions((prev) => prev.map((r) => (r.id === region.id ? saved : r)))
      showToast('Updated region boundary & mask.')
    } catch (err) {
      showToast(extractApiError(err), 'error')
    }
  }

  const handleDraftVertexDrag = (idx, e) => {
    const newPt = toImage(e.target.x(), e.target.y())
    setDraftPoints((prev) => prev.map((pt, i) => (i === idx ? newPt : pt)))
  }

  const handleUpdateSelected = async (patch) => {
    if (!selectedRegion) return
    try {
      const saved = await regionsApi.update(projectId, selectedRegion.id, patch)
      setRegions((prev) => prev.map((r) => (r.id === saved.id ? saved : r)))
      showToast('Region updated.')
    } catch (err) {
      showToast(extractApiError(err), 'error')
    }
  }

  const handleDeleteRegion = async (id) => {
    try {
      await regionsApi.remove(projectId, id)
      setRegions((prev) => prev.filter((r) => r.id !== id))
      if (selectedId === id) setSelectedId(null)
      showToast('Region deleted.')
    } catch (err) {
      showToast(extractApiError(err), 'error')
    }
  }

  if (!project) {
    return (
      <div className="flex h-64 items-center justify-center text-slate-500">
        <Loader2 className="mr-2 h-5 w-5 animate-spin" /> Loading project...
      </div>
    )
  }

  return (
    <div className="space-y-5">
      <ProjectStepper
        projectId={project.id}
        projectName={project.project_name}
        currentStep="regions"
        completed={{
          upload: Boolean(project.original_image_path),
          regions: regions.length > 0,
          materials: (project.assignments?.length || 0) > 0,
          preview: Boolean(project.redesigned_image_path),
          estimate: Object.keys(project.latest_estimates || {}).length > 0,
        }}
      />

      {/* Toolbar */}
      <div className="card flex flex-wrap items-center justify-between gap-3 p-3">
        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={() => setMode('draw')}
            className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-2 text-xs font-semibold transition ${
              mode === 'draw' ? 'bg-brand-600 text-white' : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
            }`}
          >
            <PenTool className="h-3.5 w-3.5" />
            Draw Polygon
          </button>
          <button
            onClick={() => setMode('select')}
            className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-2 text-xs font-semibold transition ${
              mode === 'select' ? 'bg-brand-600 text-white' : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
            }`}
          >
            <MousePointer2 className="h-3.5 w-3.5" />
            Select / Edit Points
          </button>
          <button
            onClick={() => setMode('assist')}
            disabled={assisting}
            className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-2 text-xs font-semibold transition ${
              mode === 'assist' ? 'bg-purple-600 text-white' : 'bg-purple-50 text-purple-700 border border-purple-200 hover:bg-purple-100'
            }`}
          >
            {assisting ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Wand2 className="h-3.5 w-3.5" />}
            {caps?.sam_available ? 'SAM Click-Assist' : 'Click-Assist Boundary'}
          </button>
        </div>

        <div className="text-xs text-slate-500">
          {mode === 'draw' && 'Click points on the photo to outline a section. Drag blue dots to adjust.'}
          {mode === 'select' && 'Click a region to select it, then drag its corner handles to reshape.'}
          {mode === 'assist' &&
            (caps?.sam_available
              ? 'Click inside a building section for pretrained SAM mask suggestion.'
              : 'Click inside a building section for OpenCV GrabCut fallback suggestion (SAM not configured).')}
        </div>
      </div>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
        {/* Canvas */}
        <div className="space-y-3 lg:col-span-2">
          <div
            ref={containerRef}
            className="card overflow-hidden bg-slate-900 p-2 flex items-center justify-center"
          >
            {imageEl ? (
              <Stage
                width={stageSize.width}
                height={stageSize.height}
                onClick={handleStageClick}
                className={mode === 'draw' || mode === 'assist' ? 'cursor-crosshair' : 'cursor-default'}
              >
                <Layer>
                  <KonvaImage image={imageEl} width={stageSize.width} height={stageSize.height} />

                  {/* Existing saved regions */}
                  {regions.map((r) => {
                    const color = REGION_COLOR_MAP[r.region_type] || '#2563EB'
                    const isSel = r.id === selectedId
                    const flat = r.polygon_coordinates.flatMap((pt) => toCanvas(pt))
                    return (
                      <Line
                        key={r.id}
                        points={flat}
                        closed
                        fill={isSel ? `${color}55` : `${color}30`}
                        stroke={color}
                        strokeWidth={isSel ? 3 : 2}
                        onClick={() => {
                          setSelectedId(r.id)
                          setMode('select')
                        }}
                      />
                    )
                  })}

                  {/* Vertex handles for selected region */}
                  {selectedRegion &&
                    mode === 'select' &&
                    selectedRegion.polygon_coordinates.map((pt, idx) => {
                      const [cx, cy] = toCanvas(pt)
                      return (
                        <Circle
                          key={`sel-${selectedRegion.id}-${idx}`}
                          name="vertex-handle"
                          x={cx}
                          y={cy}
                          radius={6}
                          fill="#ffffff"
                          stroke={REGION_COLOR_MAP[selectedRegion.region_type] || '#2563EB'}
                          strokeWidth={2.5}
                          draggable
                          onDragEnd={(e) => handleVertexDragEnd(selectedRegion, idx, e)}
                        />
                      )
                    })}

                  {/* Active draft polygon */}
                  {draftPoints.length > 0 && (
                    <>
                      <Line
                        points={draftPoints.flatMap((pt) => toCanvas(pt))}
                        closed={draftPoints.length >= 3}
                        fill={`${REGION_COLOR_MAP[draftType] || '#2563EB'}40`}
                        stroke="#FACC15"
                        strokeWidth={2.5}
                        dash={[6, 4]}
                      />
                      {draftPoints.map((pt, idx) => {
                        const [cx, cy] = toCanvas(pt)
                        return (
                          <Circle
                            key={`draft-${idx}`}
                            name="vertex-handle"
                            x={cx}
                            y={cy}
                            radius={idx === 0 ? 7 : 5.5}
                            fill={idx === 0 ? '#FACC15' : '#38BDF8'}
                            stroke="#0F172A"
                            strokeWidth={1.5}
                            draggable
                            onDragMove={(e) => handleDraftVertexDrag(idx, e)}
                          />
                        )
                      })}
                    </>
                  )}
                </Layer>
              </Stage>
            ) : (
              <div className="flex h-72 items-center justify-center text-sm text-slate-400">
                Upload an exterior house photo first to start identifying building regions.
              </div>
            )}
          </div>

          {assistNotice && (
            <div className="rounded-lg border border-purple-200 bg-purple-50 p-3 text-xs text-purple-900">
              <strong>{assistNotice.is_ai_model ? 'AI Segmentation (SAM):' : 'Local CV Fallback (GrabCut):'}</strong>{' '}
              {assistNotice.label_notice}
            </div>
          )}

          {/* Draft Save Bar */}
          {draftPoints.length > 0 && (
            <div className="card border-amber-200 bg-amber-50/70 p-4">
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                <div>
                  <label className="label-text">Region Type</label>
                  <select
                    value={draftType}
                    onChange={(e) => setDraftType(e.target.value)}
                    className="input-field"
                  >
                    {REGION_TYPES.map((rt) => (
                      <option key={rt.value} value={rt.value}>
                        {rt.label}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="label-text">Section Label</label>
                  <input
                    value={draftLabel}
                    onChange={(e) => setDraftLabel(e.target.value)}
                    placeholder={`e.g., Front ${REGION_LABEL_MAP[draftType]}`}
                    className="input-field"
                  />
                </div>
                <div className="flex items-end gap-2">
                  <button
                    onClick={() => setDraftPoints((p) => p.slice(0, -1))}
                    className="btn-secondary !px-3"
                    title="Undo last point"
                  >
                    <Undo2 className="h-4 w-4" />
                  </button>
                  <button
                    onClick={() => {
                      setDraftPoints([])
                      setAssistNotice(null)
                    }}
                    className="btn-secondary !px-3 text-rose-600"
                    title="Clear draft"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                  <button
                    onClick={handleSaveDraftRegion}
                    disabled={saving || draftPoints.length < 3}
                    className="btn-primary flex-1"
                  >
                    <Save className="h-4 w-4" />
                    Save ({draftPoints.length} pts)
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Right Sidebar: Regions List & Editor */}
        <div className="space-y-4">
          <div className="card p-4">
            <div className="mb-3 flex items-center justify-between">
              <h3 className="text-sm font-bold text-slate-900">
                Identified Regions ({regions.length})
              </h3>
              <span className="text-[11px] font-medium text-slate-500">Click to edit</span>
            </div>

            {regions.length === 0 ? (
              <div className="rounded-lg border border-dashed border-slate-200 bg-slate-50 p-5 text-center text-xs text-slate-500">
                No regions outlined yet. Pick <strong>Draw Polygon</strong> and click the corners of
                your main wall, balcony, pillars, windows, or railing.
              </div>
            ) : (
              <div className="max-h-72 space-y-2 overflow-y-auto pr-1">
                {regions.map((r) => {
                  const color = REGION_COLOR_MAP[r.region_type] || '#64748B'
                  const isSel = r.id === selectedId
                  return (
                    <div
                      key={r.id}
                      onClick={() => {
                        setSelectedId(r.id)
                        setMode('select')
                      }}
                      className={`flex cursor-pointer items-center justify-between rounded-lg border p-2.5 transition ${
                        isSel
                          ? 'border-brand-500 bg-brand-50'
                          : 'border-slate-200 bg-white hover:bg-slate-50'
                      }`}
                    >
                      <div className="flex items-center gap-2.5 min-w-0">
                        <span
                          className="h-3.5 w-3.5 shrink-0 rounded-full border border-white shadow-sm"
                          style={{ backgroundColor: color }}
                        />
                        <div className="min-w-0">
                          <div className="truncate text-xs font-bold text-slate-900">{r.label}</div>
                          <div className="text-[11px] text-slate-500">
                            {REGION_LABEL_MAP[r.region_type] || r.region_type} •{' '}
                            {r.source_type === 'manual' ? 'Manual' : r.source_type.replace('_', ' ')}
                          </div>
                        </div>
                      </div>
                      <button
                        onClick={(e) => {
                          e.stopPropagation()
                          handleDeleteRegion(r.id)
                        }}
                        className="rounded p-1 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                        title="Delete region"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  )
                })}
              </div>
            )}
          </div>

          {selectedRegion && (
            <div className="card space-y-3 p-4 border-brand-200">
              <h4 className="text-xs font-bold uppercase tracking-wider text-brand-700">
                Edit Selected Region
              </h4>
              <div>
                <label className="label-text">Label</label>
                <input
                  value={selectedRegion.label}
                  onChange={(e) =>
                    setRegions((prev) =>
                      prev.map((r) =>
                        r.id === selectedRegion.id ? { ...r, label: e.target.value } : r
                      )
                    )
                  }
                  onBlur={() => handleUpdateSelected({ label: selectedRegion.label })}
                  className="input-field"
                />
              </div>
              <div>
                <label className="label-text">Building Component Type</label>
                <select
                  value={selectedRegion.region_type}
                  onChange={(e) => handleUpdateSelected({ region_type: e.target.value })}
                  className="input-field"
                >
                  {REGION_TYPES.map((rt) => (
                    <option key={rt.value} value={rt.value}>
                      {rt.label}
                    </option>
                  ))}
                </select>
              </div>
              {selectedRegion.region_type === 'pillar' && (
                <div>
                  <label className="label-text">Exposed Pillar Sides</label>
                  <select
                    value={selectedRegion.exposed_sides || 3}
                    onChange={(e) =>
                      handleUpdateSelected({ exposed_sides: Number(e.target.value) })
                    }
                    className="input-field"
                  >
                    <option value={1}>1 Side (Front only)</option>
                    <option value={2}>2 Sides (Corner)</option>
                    <option value={3}>3 Sides (Attached to wall)</option>
                    <option value={4}>4 Sides (Free-standing)</option>
                  </select>
                </div>
              )}
              <label className="flex items-center gap-2 text-xs font-medium text-slate-700">
                <input
                  type="checkbox"
                  checked={selectedRegion.confirmation_status}
                  onChange={(e) =>
                    handleUpdateSelected({ confirmation_status: e.target.checked })
                  }
                  className="rounded border-slate-300 text-brand-600"
                />
                <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
                Boundary confirmed by user
              </label>
            </div>
          )}

          <button
            onClick={() => navigate(`/projects/${project.id}/materials`)}
            disabled={regions.length === 0}
            className="btn-accent w-full"
          >
            Continue to Material Selection
            <ArrowRight className="h-4 w-4" />
          </button>

          {/* AI Capability Honesty Box */}
          <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-[11px] text-slate-600">
            <div className="font-semibold text-slate-800 mb-1">Segmentation Status</div>
            <div>
              {caps?.sam_available
                ? '✓ Segment Anything Model (SAM) is active. Generated masks still require manual component labeling.'
                : '• Manual polygon drawing is active. Optional click-assist uses OpenCV GrabCut (SAM checkpoint not configured).'}
            </div>
          </div>
        </div>
      </div>

      <Toast message={toast?.message} type={toast?.type} onClose={() => setToast(null)} />
    </div>
  )
}
