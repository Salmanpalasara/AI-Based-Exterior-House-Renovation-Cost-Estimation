import { useEffect, useState } from 'react'
import { Link, useParams, useSearchParams } from 'react-router-dom'
import {
  AlertTriangle,
  CheckCircle2,
  FileDown,
  Loader2,
  ShieldAlert,
} from 'lucide-react'
import ProjectStepper from '../components/ProjectStepper'
import Toast from '../components/Toast'
import { projectsApi, reportsApi } from '../services/api'
import { extractApiError, formatDate, formatINR } from '../utils/constants'

export default function ReportPage() {
  const { projectId } = useParams()
  const [searchParams] = useSearchParams()
  const [project, setProject] = useState(null)
  const [designVersion, setDesignVersion] = useState(Number(searchParams.get('design')) || 1)
  const [downloading, setDownloading] = useState(false)
  const [toast, setToast] = useState(null)

  const showToast = (message, type = 'success') => {
    setToast({ message, type })
    setTimeout(() => setToast(null), 4000)
  }

  useEffect(() => {
    projectsApi
      .get(projectId)
      .then((proj) => {
        setProject(proj)
        if (!searchParams.get('design') && proj.active_design_version) {
          setDesignVersion(proj.active_design_version)
        }
      })
      .catch((err) => showToast(extractApiError(err), 'error'))
  }, [projectId])

  const handleDownloadPdf = async () => {
    setDownloading(true)
    try {
      const url = reportsApi.downloadUrl(projectId, designVersion)
      const res = await fetch(url)
      if (!res.ok) throw new Error('Could not generate PDF report.')
      const blob = await res.blob()
      const link = document.createElement('a')
      link.href = URL.createObjectURL(blob)
      link.download = `${project.project_name.replace(/[^a-z0-9]+/gi, '_')}_renovation_report.pdf`
      document.body.appendChild(link)
      link.click()
      link.remove()
      URL.revokeObjectURL(link.href)
      showToast('PDF report downloaded successfully!')
    } catch (err) {
      showToast(err.message || 'PDF download failed.', 'error')
    } finally {
      setDownloading(false)
    }
  }

  if (!project) {
    return (
      <div className="flex h-64 items-center justify-center text-slate-500">
        <Loader2 className="mr-2 h-5 w-5 animate-spin" /> Loading report summary...
      </div>
    )
  }

  const estMap = project.latest_estimates || {}
  const estimate = estMap[designVersion] || estMap[String(designVersion)] || Object.values(estMap)[0]
  const details = estimate?.calculation_details
  const totals = details?.totals || { material_cost: 0, labour_cost: 0, grand_total: 0 }
  const lineItems = details?.line_items || []
  const redesign = (project.redesigns || []).find((rd) => rd.design_version === designVersion)

  return (
    <div className="space-y-6">
      <ProjectStepper
        projectId={project.id}
        projectName={project.project_name}
        currentStep="report"
        completed={{
          upload: Boolean(project.original_image_path),
          regions: (project.regions?.length || 0) > 0,
          materials: (project.assignments?.length || 0) > 0,
          preview: Boolean(redesign || project.redesigned_image_path),
          estimate: Boolean(estimate),
          report: Boolean(estimate),
        }}
      />

      {/* Action Header */}
      <div className="card bg-gradient-to-r from-brand-700 to-brand-600 p-6 text-white flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-amber-200">
            <CheckCircle2 className="h-4 w-4" />
            Ready to Export — 5-Page Professional PDF
          </span>
          <h2 className="mt-1 text-2xl font-extrabold">{project.project_name}</h2>
          <p className="text-xs text-slate-200 mt-1">
            Project #{project.id} • Created {formatDate(project.created_at)} •{' '}
            {details?.design_name || `Design ${designVersion}`}
          </p>
        </div>

        <button
          onClick={handleDownloadPdf}
          disabled={downloading}
          className="btn-accent !px-6 !py-3 text-sm shrink-0"
        >
          {downloading ? <Loader2 className="h-5 w-5 animate-spin" /> : <FileDown className="h-5 w-5" />}
          Download Complete PDF Report
        </button>
      </div>

      {/* Before / After Preview Card */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        <div className="card overflow-hidden">
          <div className="bg-slate-100 px-4 py-2 text-xs font-bold text-slate-700">
            Original Exterior Photograph
          </div>
          {project.original_image_path ? (
            <img
              src={project.original_image_path}
              alt="Original house"
              className="h-64 w-full object-contain bg-slate-900"
            />
          ) : (
            <div className="h-64 flex items-center justify-center text-xs text-slate-400">
              No image uploaded
            </div>
          )}
        </div>
        <div className="card overflow-hidden">
          <div className="bg-brand-600 px-4 py-2 text-xs font-bold text-white">
            Redesigned Exterior Preview ({details?.design_name || `Design ${designVersion}`})
          </div>
          {redesign?.image_path || project.redesigned_image_path ? (
            <img
              src={redesign?.image_path || project.redesigned_image_path}
              alt="Redesigned house"
              className="h-64 w-full object-contain bg-slate-900"
            />
          ) : (
            <div className="h-64 flex items-center justify-center text-xs text-slate-400">
              No preview generated yet
            </div>
          )}
        </div>
      </div>

      {/* Financial Snapshot */}
      {estimate ? (
        <div className="card overflow-hidden">
          <div className="border-b border-slate-200 px-5 py-3.5 bg-slate-50 flex items-center justify-between">
            <h3 className="text-sm font-bold text-slate-900">Cost Estimation Summary (Exact PDF Values)</h3>
            <Link to={`/projects/${project.id}/estimate`} className="text-xs font-semibold text-brand-600 hover:underline">
              Edit Rates / Measurements
            </Link>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200 bg-slate-50 text-[11px] uppercase text-slate-600">
                <tr>
                  <th className="px-4 py-2.5">Section</th>
                  <th className="px-3 py-2.5">Material</th>
                  <th className="px-3 py-2.5">Quantity</th>
                  <th className="px-3 py-2.5">Material Cost</th>
                  <th className="px-3 py-2.5">Labour Cost</th>
                  <th className="px-4 py-2.5 text-right">Total</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {lineItems.map((item) => (
                  <tr key={item.assignment_id}>
                    <td className="px-4 py-2.5 font-semibold text-slate-900">{item.region_label}</td>
                    <td className="px-3 py-2.5 text-slate-600">{item.material_name}</td>
                    <td className="px-3 py-2.5">
                      {item.required_quantity} {item.quantity_unit}
                    </td>
                    <td className="px-3 py-2.5">{formatINR(item.material_cost)}</td>
                    <td className="px-3 py-2.5">{formatINR(item.labour_cost)}</td>
                    <td className="px-4 py-2.5 text-right font-bold">{formatINR(item.total_cost)}</td>
                  </tr>
                ))}
                <tr className="bg-slate-100 font-bold text-slate-900">
                  <td className="px-4 py-3" colSpan={3}>
                    GRAND TOTAL (INR)
                  </td>
                  <td className="px-3 py-3">{formatINR(totals.material_cost)}</td>
                  <td className="px-3 py-3">{formatINR(totals.labour_cost)}</td>
                  <td className="px-4 py-3 text-right text-base text-brand-700">
                    {formatINR(totals.grand_total)}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      ) : (
        <div className="card p-6 flex items-center gap-3 text-amber-800 bg-amber-50 border-amber-200 text-sm">
          <AlertTriangle className="h-5 w-5 shrink-0" />
          <span>
            No cost estimate has been calculated yet.{' '}
            <Link to={`/projects/${project.id}/estimate`} className="font-bold underline">
              Go to Measure &amp; Estimate
            </Link>{' '}
            before exporting the final report (PDF will still include available project data).
          </span>
        </div>
      )}

      {/* PDF Contents + Disclaimer */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        <div className="card p-5 space-y-2 text-xs text-slate-700">
          <h3 className="text-sm font-bold text-slate-900 mb-2">Included in the 5-Page PDF Report</h3>
          <p><strong>Page 1:</strong> Project Overview &amp; Original House Photograph</p>
          <p><strong>Page 2:</strong> Redesigned Preview, Before/After Comparison &amp; Material Summary</p>
          <p><strong>Page 3:</strong> Surface Area Summary, Quantities, Wastage &amp; Formulas</p>
          <p><strong>Page 4:</strong> Category-Wise Cost Table, Grand Total &amp; Cost Chart</p>
          <p><strong>Page 5:</strong> Assumptions, Methodology &amp; Advisory Limitations</p>
        </div>

        <div className="card p-5 bg-amber-50/70 border-amber-200 space-y-2 text-xs text-amber-900">
          <div className="flex items-center gap-2 text-sm font-bold">
            <ShieldAlert className="h-4 w-4 text-amber-600" />
            Assumptions &amp; Limitations
          </div>
          <p>
            • Surface measurements derived from a single 2D photograph or reference ratios are
            approximate due to perspective distortion and hidden depths.
          </p>
          <p>
            • Material and labour rates default to configurable sample prices — always confirm
            actual quantities and pricing with a qualified contractor.
          </p>
          <p>
            • Visual previews are conceptual approximations and are not construction-ready drawings.
          </p>
        </div>
      </div>

      <Toast message={toast?.message} type={toast?.type} onClose={() => setToast(null)} />
    </div>
  )
}
