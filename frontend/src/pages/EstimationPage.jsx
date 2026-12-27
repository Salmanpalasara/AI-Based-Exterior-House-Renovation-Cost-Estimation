import { useEffect, useMemo, useState } from 'react'
import { useNavigate, useParams, useSearchParams } from 'react-router-dom'
import {
  AlertTriangle,
  ArrowRight,
  Calculator,
  Loader2,
  Ruler,
  Save,
} from 'lucide-react'
import ProjectStepper from '../components/ProjectStepper'
import Toast from '../components/Toast'
import { estimationApi, measurementsApi, projectsApi } from '../services/api'
import {
  CONFIDENCE_BADGE,
  REGION_LABEL_MAP,
  extractApiError,
  formatINR,
} from '../utils/constants'

export default function EstimationPage() {
  const { projectId } = useParams()
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()

  const [project, setProject] = useState(null)
  const [designVersion, setDesignVersion] = useState(Number(searchParams.get('design')) || 1)
  const [measRows, setMeasRows] = useState([])
  const [estimate, setEstimate] = useState(null)

  // Reference scale state
  const [refLabel, setRefLabel] = useState('Entrance door width')
  const [refFeet, setRefFeet] = useState('3')
  const [refPixels, setRefPixels] = useState('120')
  const [refIsAssumption, setRefIsAssumption] = useState(true)
  const [autoSubtract, setAutoSubtract] = useState(true)

  // Local editable rate overrides keyed by assignment_id
  const [rateDrafts, setRateDrafts] = useState({})
  const [busy, setBusy] = useState(false)
  const [toast, setToast] = useState(null)

  const showToast = (message, type = 'success') => {
    setToast({ message, type })
    setTimeout(() => setToast(null), 4000)
  }

  const hydrate = (proj, targetVersion) => {
    setProject(proj)
    const mMap = {}
    for (const m of proj.measurements || []) mMap[m.region_id] = m

    setMeasRows(
      (proj.regions || []).map((r) => {
        const m = mMap[r.id]
        return {
          region_id: r.id,
          label: r.label,
          region_type: r.region_type,
          width: m?.width ?? r.width ?? '',
          height: m?.height ?? r.height ?? '',
          depth: m?.depth ?? r.depth ?? '',
          length: m?.length ?? r.length ?? '',
          exposed_sides: m?.exposed_sides ?? r.exposed_sides ?? 3,
          subtracted_opening_area: m?.subtracted_opening_area ?? 0,
          net_area: m?.net_area ?? r.area ?? 0,
          unit: m?.unit ?? (r.region_type === 'railing' ? 'running ft' : 'sq.ft'),
          measurement_method: m?.measurement_method ?? 'user_measured',
          confidence_label: m?.confidence_label ?? 'Assumption-based estimate',
        }
      })
    )

    if (proj.reference_scale) {
      setRefLabel(proj.reference_scale.reference_label || 'Entrance door width')
      setRefFeet(String(proj.reference_scale.actual_value_ft || 3))
      setRefPixels(String(proj.reference_scale.pixel_length || 120))
      setRefIsAssumption(Boolean(proj.reference_scale.is_assumption))
    }

    const estMap = proj.latest_estimates || {}
    const latestEst = estMap[targetVersion] || estMap[String(targetVersion)] || null
    setEstimate(latestEst)

    const drafts = {}
    for (const a of proj.assignments || []) {
      if (a.design_version === targetVersion) {
        drafts[a.id] = {
          assignment_id: a.id,
          region_id: a.region_id,
          material_rate: a.selected_material_rate,
          labour_rate: a.selected_labour_rate,
          labour_method: a.selected_labour_method,
          coverage: a.selected_coverage,
          wastage_percentage: a.selected_wastage_percentage,
          coats: a.selected_coats,
        }
      }
    }
    setRateDrafts(drafts)
  }

  useEffect(() => {
    projectsApi
      .get(projectId)
      .then((proj) => {
        const v = Number(searchParams.get('design')) || proj.active_design_version || 1
        setDesignVersion(v)
        hydrate(proj, v)
      })
      .catch((err) => showToast(extractApiError(err), 'error'))
  }, [projectId])

  const updateMeasField = (regionId, field, value) => {
    setMeasRows((prev) =>
      prev.map((row) =>
        row.region_id === regionId
          ? {
              ...row,
              [field]: value,
              measurement_method: 'manual_correction',
              confidence_label: 'User measured',
            }
          : row
      )
    )
  }

  const handleAutoEstimateFromRef = async () => {
    const ft = parseFloat(refFeet)
    const px = parseFloat(refPixels)
    if (!(ft > 0) || !(px > 0)) {
      showToast('Enter positive numbers for both real-world feet and pixel length.', 'error')
      return
    }
    setBusy(true)
    try {
      await measurementsApi.saveBatch(projectId, {
        auto_estimate_from_reference: true,
        auto_subtract_openings: autoSubtract,
        reference_scale: {
          reference_label: refLabel || 'Reference dimension',
          actual_value_ft: ft,
          pixel_length: px,
          orientation: 'horizontal',
          is_assumption: refIsAssumption,
        },
        measurements: [],
      })
      const proj = await projectsApi.get(projectId)
      hydrate(proj, designVersion)
      showToast('Estimated all regions using the reference pixel scale.')
    } catch (err) {
      showToast(extractApiError(err), 'error')
    } finally {
      setBusy(false)
    }
  }

  const handleSaveMeasurementsAndRecalc = async () => {
    setBusy(true)
    try {
      const payloadItems = measRows
        .filter((r) => r.width !== '' || r.height !== '' || r.length !== '')
        .map((r) => ({
          region_id: r.region_id,
          width: r.width !== '' ? Number(r.width) : null,
          height: r.height !== '' ? Number(r.height) : null,
          depth: r.depth !== '' ? Number(r.depth) : null,
          length: r.length !== '' ? Number(r.length) : null,
          exposed_sides: Number(r.exposed_sides) || 3,
          unit: r.unit,
          measurement_method: r.measurement_method || 'user_measured',
          confirmation_status: true,
        }))

      if (payloadItems.length > 0) {
        await measurementsApi.saveBatch(projectId, {
          auto_estimate_from_reference: false,
          auto_subtract_openings: autoSubtract,
          measurements: payloadItems,
        })
      }

      const overrides = Object.values(rateDrafts).map((d) => ({
        assignment_id: d.assignment_id,
        region_id: d.region_id,
        material_rate: Number(d.material_rate),
        labour_rate: Number(d.labour_rate),
        labour_method: d.labour_method,
        coverage: Number(d.coverage) > 0 ? Number(d.coverage) : 1,
        wastage_percentage: Number(d.wastage_percentage),
        coats: Math.max(1, Number(d.coats) || 1),
      }))

      await estimationApi.run(projectId, {
        design_version: designVersion,
        overrides,
        persist_overrides: true,
      })

      const proj = await projectsApi.get(projectId)
      hydrate(proj, designVersion)
      showToast('Measurements, quantities & cost estimate updated!')
    } catch (err) {
      showToast(extractApiError(err), 'error')
    } finally {
      setBusy(false)
    }
  }

  const updateRateField = (assignmentId, field, value) => {
    setRateDrafts((prev) => ({
      ...prev,
      [assignmentId]: { ...prev[assignmentId], [field]: value },
    }))
  }

  const details = estimate?.calculation_details
  const lineItems = details?.line_items || []
  const areaSum = details?.area_summary || {}
  const totals = details?.totals || { material_cost: 0, labour_cost: 0, grand_total: 0 }
  const matPct = totals.grand_total > 0 ? Math.round((totals.material_cost / totals.grand_total) * 100) : 50

  if (!project) {
    return (
      <div className="flex h-64 items-center justify-center text-slate-500">
        <Loader2 className="mr-2 h-5 w-5 animate-spin" /> Loading estimator...
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <ProjectStepper
        projectId={project.id}
        projectName={project.project_name}
        currentStep="estimate"
        completed={{
          upload: Boolean(project.original_image_path),
          regions: (project.regions?.length || 0) > 0,
          materials: (project.assignments?.length || 0) > 0,
          preview: Boolean(project.redesigned_image_path),
          estimate: Boolean(estimate),
        }}
      />

      {/* Single-Image Honesty Warning */}
      <div className="flex items-start gap-2.5 rounded-xl border border-amber-200 bg-amber-50 p-3.5 text-xs text-amber-900">
        <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
        <div>
          <strong>Transparency Notice:</strong> A single 2D photograph cannot determine exact real-world
          depth or wall sizes due to perspective distortion. Enter actual site measurements below
          whenever available, or use the reference scale helper (clearly labeled as estimated). All
          initial prices are configurable sample rates — not verified contractor quotations.
        </div>
      </div>

      {/* Reference Scale Calibrator */}
      <div className="card p-5">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Ruler className="h-5 w-5 text-brand-600" />
            <div>
              <h2 className="text-base font-bold text-slate-900">
                Reference Dimension Scale Helper
              </h2>
              <p className="text-xs text-slate-500">
                Example: Actual door width 3 ft ÷ 120 px in photo = <strong>0.025 ft/px</strong>
              </p>
            </div>
          </div>
          <label className="flex items-center gap-2 text-xs font-medium text-slate-700">
            <input
              type="checkbox"
              checked={autoSubtract}
              onChange={(e) => setAutoSubtract(e.target.checked)}
              className="rounded border-slate-300 text-brand-600"
            />
            Auto-subtract windows &amp; doors from overlapping walls
          </label>
        </div>

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-5">
          <div className="lg:col-span-2">
            <label className="label-text">Reference Object</label>
            <input
              value={refLabel}
              onChange={(e) => setRefLabel(e.target.value)}
              className="input-field"
              placeholder="e.g., Entrance door width"
            />
          </div>
          <div>
            <label className="label-text">Actual Size (ft)</label>
            <input
              type="number"
              step="0.1"
              min="0.1"
              value={refFeet}
              onChange={(e) => setRefFeet(e.target.value)}
              className="input-field"
            />
          </div>
          <div>
            <label className="label-text">Photo Width (px)</label>
            <input
              type="number"
              step="1"
              min="1"
              value={refPixels}
              onChange={(e) => setRefPixels(e.target.value)}
              className="input-field"
            />
          </div>
          <div className="flex items-end">
            <button
              onClick={handleAutoEstimateFromRef}
              disabled={busy || measRows.length === 0}
              className="btn-secondary w-full !py-2 text-xs"
            >
              Auto-Estimate Regions
            </button>
          </div>
        </div>
        <label className="mt-2 inline-flex items-center gap-2 text-xs text-slate-600">
          <input
            type="checkbox"
            checked={refIsAssumption}
            onChange={(e) => setRefIsAssumption(e.target.checked)}
            className="rounded border-slate-300"
          />
          This reference dimension is an assumption (not physically tape-measured)
        </label>
      </div>

      {/* Editable Region Measurements Table */}
      <div className="card overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 px-5 py-3.5 bg-slate-50/70">
          <div>
            <h3 className="text-sm font-bold text-slate-900">1. Building Section Measurements</h3>
            <p className="text-xs text-slate-500">
              Edit dimensions in feet. Walls subtract openings automatically; pillars use exposed perimeter × height.
            </p>
          </div>
          <button
            onClick={handleSaveMeasurementsAndRecalc}
            disabled={busy}
            className="btn-primary !py-2 text-xs"
          >
            {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
            Save &amp; Calculate Cost
          </button>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 bg-slate-50 text-[11px] uppercase tracking-wider text-slate-600">
              <tr>
                <th className="px-4 py-2.5">Section</th>
                <th className="px-3 py-2.5">Width (ft)</th>
                <th className="px-3 py-2.5">Height (ft)</th>
                <th className="px-3 py-2.5">Depth / Length</th>
                <th className="px-3 py-2.5">Openings Ded.</th>
                <th className="px-3 py-2.5">Net Result</th>
                <th className="px-4 py-2.5">Confidence</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {measRows.map((row) => (
                <tr key={row.region_id} className="hover:bg-slate-50/60">
                  <td className="px-4 py-2.5">
                    <div className="font-bold text-slate-900">{row.label}</div>
                    <div className="text-[11px] text-slate-500">
                      {REGION_LABEL_MAP[row.region_type] || row.region_type}
                    </div>
                  </td>
                  <td className="px-3 py-2">
                    <input
                      type="number"
                      step="0.1"
                      min="0"
                      value={row.width}
                      onChange={(e) => updateMeasField(row.region_id, 'width', e.target.value)}
                      className="input-field !w-24 !py-1 text-xs"
                      placeholder="0"
                    />
                  </td>
                  <td className="px-3 py-2">
                    <input
                      type="number"
                      step="0.1"
                      min="0"
                      value={row.height}
                      onChange={(e) => updateMeasField(row.region_id, 'height', e.target.value)}
                      className="input-field !w-24 !py-1 text-xs"
                      placeholder="0"
                    />
                  </td>
                  <td className="px-3 py-2">
                    {row.region_type === 'pillar' ? (
                      <div className="flex items-center gap-1.5">
                        <input
                          type="number"
                          step="0.1"
                          min="0"
                          value={row.depth}
                          onChange={(e) => updateMeasField(row.region_id, 'depth', e.target.value)}
                          className="input-field !w-16 !py-1 text-xs"
                          placeholder="Depth"
                        />
                        <select
                          value={row.exposed_sides}
                          onChange={(e) =>
                            updateMeasField(row.region_id, 'exposed_sides', Number(e.target.value))
                          }
                          className="input-field !w-20 !py-1 text-[11px]"
                        >
                          <option value={1}>1 side</option>
                          <option value={2}>2 sides</option>
                          <option value={3}>3 sides</option>
                          <option value={4}>4 sides</option>
                        </select>
                      </div>
                    ) : row.region_type === 'railing' ? (
                      <input
                        type="number"
                        step="0.1"
                        min="0"
                        value={row.length}
                        onChange={(e) => updateMeasField(row.region_id, 'length', e.target.value)}
                        className="input-field !w-24 !py-1 text-xs"
                        placeholder="Length ft"
                      />
                    ) : (
                      <span className="text-slate-400">—</span>
                    )}
                  </td>
                  <td className="px-3 py-2 font-medium text-rose-700">
                    {row.subtracted_opening_area > 0 ? `−${row.subtracted_opening_area} sq.ft` : '—'}
                  </td>
                  <td className="px-3 py-2 font-bold text-slate-900">
                    {row.region_type === 'railing'
                      ? `${Number(row.length || row.width || 0).toFixed(2)} rft`
                      : `${Number(row.net_area || 0).toFixed(2)} sq.ft`}
                  </td>
                  <td className="px-4 py-2">
                    <span
                      className={`inline-block rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                        CONFIDENCE_BADGE[row.confidence_label] || 'bg-slate-100 text-slate-700'
                      }`}
                    >
                      {row.confidence_label}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Grand Total & Summary Cards */}
      {estimate && (
        <>
          <div className="grid grid-cols-1 gap-4 md:grid-cols-4">
            <div className="card p-4 bg-gradient-to-br from-brand-700 to-brand-600 text-white md:col-span-2">
              <div className="text-xs font-semibold uppercase tracking-wider text-brand-100">
                Estimated Grand Total — {details?.design_name || `Design ${designVersion}`}
              </div>
              <div className="mt-1 text-3xl font-extrabold">{formatINR(totals.grand_total)}</div>
              <div className="mt-3 h-2.5 w-full overflow-hidden rounded-full bg-white/20">
                <div className="h-full bg-amber-300" style={{ width: `${matPct}%` }} />
              </div>
              <div className="mt-1.5 flex justify-between text-[11px] text-brand-100">
                <span>Material ({matPct}%): {formatINR(totals.material_cost)}</span>
                <span>Labour ({100 - matPct}%): {formatINR(totals.labour_cost)}</span>
              </div>
            </div>

            <div className="card p-4">
              <div className="text-xs font-semibold text-slate-500">Total Material Cost</div>
              <div className="mt-1 text-2xl font-bold text-slate-900">
                {formatINR(totals.material_cost)}
              </div>
              <div className="mt-2 text-[11px] text-slate-500">
                Includes configured wastage allowances
              </div>
            </div>

            <div className="card p-4">
              <div className="text-xs font-semibold text-slate-500">Total Labour Cost</div>
              <div className="mt-1 text-2xl font-bold text-slate-900">
                {formatINR(totals.labour_cost)}
              </div>
              <div className="mt-2 text-[11px] text-slate-500">
                Area- or quantity-based per category
              </div>
            </div>
          </div>

          {/* Area KPI Strip */}
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
            {[
              ['Wall Net Area', `${areaSum.wall_area_sqft || 0} sq.ft`],
              ['Balcony Area', `${areaSum.balcony_area_sqft || 0} sq.ft`],
              ['Pillar Area', `${areaSum.pillar_area_sqft || 0} sq.ft`],
              ['Cladding Area', `${areaSum.cladding_area_sqft || 0} sq.ft`],
              ['Railing Length', `${areaSum.railing_length_ft || 0} rft`],
              ['Openings Ded.', `${areaSum.openings_subtracted_sqft || 0} sq.ft`],
            ].map(([label, val]) => (
              <div key={label} className="card p-3">
                <div className="text-[11px] text-slate-500">{label}</div>
                <div className="text-sm font-bold text-slate-900">{val}</div>
              </div>
            ))}
          </div>

          {/* Editable Rates & Cost Breakdown Table */}
          <div className="card overflow-hidden">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 px-5 py-3.5 bg-slate-50/70">
              <div>
                <h3 className="text-sm font-bold text-slate-900">
                  2. Editable Rates, Quantities &amp; Cost Breakdown
                </h3>
                <p className="text-xs text-slate-500">
                  Modify material rate, labour rate, coverage, coats, or wastage — click Recalculate to update backend totals.
                </p>
              </div>
              <button
                onClick={handleSaveMeasurementsAndRecalc}
                disabled={busy}
                className="btn-accent !py-2 text-xs"
              >
                <Calculator className="h-4 w-4" />
                Recalculate Estimate
              </button>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-slate-200 bg-slate-50 text-[11px] uppercase tracking-wider text-slate-600">
                  <tr>
                    <th className="px-4 py-2.5">Section &amp; Material</th>
                    <th className="px-2 py-2.5">Net Size</th>
                    <th className="px-2 py-2.5">Cov. / Coats</th>
                    <th className="px-2 py-2.5">Wastage %</th>
                    <th className="px-2 py-2.5">Final Qty</th>
                    <th className="px-2 py-2.5">Mat. Rate (₹)</th>
                    <th className="px-2 py-2.5">Mat. Cost</th>
                    <th className="px-2 py-2.5">Lab. Rate (₹)</th>
                    <th className="px-2 py-2.5">Lab. Cost</th>
                    <th className="px-4 py-2.5 text-right">Row Total</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {lineItems.map((item) => {
                    const draft = rateDrafts[item.assignment_id] || {}
                    return (
                      <tr key={item.assignment_id} className="hover:bg-slate-50/50">
                        <td className="px-4 py-2.5">
                          <div className="font-bold text-slate-900">{item.region_label}</div>
                          <div className="text-[11px] text-slate-600">{item.material_name}</div>
                          <div className="text-[10px] text-slate-400">{item.formula}</div>
                        </td>
                        <td className="px-2 py-2 whitespace-nowrap font-medium">
                          {item.measure_value} {item.measure_unit}
                        </td>
                        <td className="px-2 py-2">
                          <div className="flex flex-col gap-1">
                            <input
                              type="number"
                              step="0.5"
                              min="0.1"
                              value={draft.coverage ?? item.coverage}
                              onChange={(e) =>
                                updateRateField(item.assignment_id, 'coverage', e.target.value)
                              }
                              className="input-field !w-16 !py-0.5 text-[11px]"
                              title="Coverage per unit"
                            />
                            {item.category.toLowerCase().includes('paint') && (
                              <input
                                type="number"
                                min="1"
                                max="5"
                                value={draft.coats ?? item.coats}
                                onChange={(e) =>
                                  updateRateField(item.assignment_id, 'coats', e.target.value)
                                }
                                className="input-field !w-16 !py-0.5 text-[11px]"
                                title="Coats"
                              />
                            )}
                          </div>
                        </td>
                        <td className="px-2 py-2">
                          <input
                            type="number"
                            step="1"
                            min="0"
                            max="50"
                            value={draft.wastage_percentage ?? item.wastage_percentage}
                            onChange={(e) =>
                              updateRateField(item.assignment_id, 'wastage_percentage', e.target.value)
                            }
                            className="input-field !w-14 !py-0.5 text-[11px]"
                          />
                        </td>
                        <td className="px-2 py-2 whitespace-nowrap font-bold text-brand-700">
                          {item.required_quantity} {item.quantity_unit}
                        </td>
                        <td className="px-2 py-2">
                          <input
                            type="number"
                            step="1"
                            min="0"
                            value={draft.material_rate ?? item.material_rate}
                            onChange={(e) =>
                              updateRateField(item.assignment_id, 'material_rate', e.target.value)
                            }
                            className="input-field !w-20 !py-0.5 text-[11px]"
                          />
                        </td>
                        <td className="px-2 py-2 whitespace-nowrap font-medium">
                          {formatINR(item.material_cost)}
                        </td>
                        <td className="px-2 py-2">
                          <div className="flex flex-col gap-1">
                            <input
                              type="number"
                              step="1"
                              min="0"
                              value={draft.labour_rate ?? item.labour_rate}
                              onChange={(e) =>
                                updateRateField(item.assignment_id, 'labour_rate', e.target.value)
                              }
                              className="input-field !w-20 !py-0.5 text-[11px]"
                            />
                            <select
                              value={draft.labour_method ?? item.labour_method}
                              onChange={(e) =>
                                updateRateField(item.assignment_id, 'labour_method', e.target.value)
                              }
                              className="input-field !w-20 !py-0.5 text-[10px]"
                            >
                              <option value="area">/sq.ft</option>
                              <option value="quantity">/unit</option>
                            </select>
                          </div>
                        </td>
                        <td className="px-2 py-2 whitespace-nowrap font-medium">
                          {formatINR(item.labour_cost)}
                        </td>
                        <td className="px-4 py-2 text-right whitespace-nowrap font-bold text-slate-900">
                          {formatINR(item.total_cost)}
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          </div>

          <div className="flex justify-end">
            <button
              onClick={() => navigate(`/projects/${project.id}/report?design=${designVersion}`)}
              className="btn-accent !px-6"
            >
              View &amp; Download 5-Page PDF Report
              <ArrowRight className="h-4 w-4" />
            </button>
          </div>
        </>
      )}

      {!estimate && (
        <div className="card p-8 text-center">
          <Calculator className="mx-auto h-8 w-8 text-brand-500" />
          <h3 className="mt-2 text-base font-bold text-slate-900">
            Ready to calculate Design {designVersion} quantities &amp; cost
          </h3>
          <p className="mt-1 text-xs text-slate-500 max-w-md mx-auto">
            Review the dimensions above (or click Auto-Estimate Regions) and then press{' '}
            <strong>Save &amp; Calculate Cost</strong> to generate the full breakdown.
          </p>
          <button onClick={handleSaveMeasurementsAndRecalc} disabled={busy} className="btn-primary mt-4">
            <Calculator className="h-4 w-4" />
            Calculate Renovation Estimate
          </button>
        </div>
      )}

      <Toast message={toast?.message} type={toast?.type} onClose={() => setToast(null)} />
    </div>
  )
}
